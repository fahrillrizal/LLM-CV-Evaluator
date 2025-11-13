from sqlalchemy.orm import Session
from app.db.session import SessionLocal
from datetime import datetime
from tenacity import retry, stop_after_attempt, wait_exponential
import json
import logging

from app.models.evaluation_job import EvaluationJob, JobStatus
from app.models.uploaded_file import UploadedFile
from app.services.llm_client import LLMClient
from app.services.rag_service import retrieve
from app.services.pdf_utils import extract_text
from app.core.config import settings

logger = logging.getLogger(__name__)

PROMPT_CV = """You are an expert technical recruiter. Evaluate the candidate's CV using the structured scoring rubric below.

**EVALUATION FRAMEWORK:**
You must score each parameter on a 1-5 scale according to the specific criteria provided.

**PARAMETER 1: Technical Skills Match (Weight: 40%)**
Description: Alignment with job requirements (backend, databases, APIs, cloud, AI/LLM).
Scoring:
- 1 = Irrelevant skills
- 2 = Few overlaps
- 3 = Partial match
- 4 = Strong match
- 5 = Excellent match + AI/LLM exposure

**PARAMETER 2: Experience Level (Weight: 25%)**
Description: Years of experience and project complexity.
Scoring:
- 1 = <1 yr / trivial projects
- 2 = 1-2 yrs
- 3 = 2-3 yrs with mid-scale projects
- 4 = 3-4 yrs solid track record
- 5 = 5+ yrs / high-impact projects

**PARAMETER 3: Relevant Achievements (Weight: 20%)**
Description: Impact of past work (scaling, performance, adoption).
Scoring:
- 1 = No clear achievements
- 2 = Minimal improvements
- 3 = Some measurable outcomes
- 4 = Significant contributions
- 5 = Major/measurable impact

**PARAMETER 4: Cultural/Collaboration Fit (Weight: 15%)**
Description: Communication, learning mindset, teamwork/leadership.
Scoring:
- 1 = Not demonstrated
- 2 = Minimal
- 3 = Average
- 4 = Good
- 5 = Excellent and well-demonstrated

**OUTPUT FORMAT (MUST be valid JSON):**
{{
  "technical_skills_match": <integer 1-5>,
  "experience_level": <integer 1-5>,
  "relevant_achievements": <integer 1-5>,
  "cultural_collaboration_fit": <integer 1-5>,
  "cv_feedback": "<2-4 sentences explaining the scores, highlighting strengths and gaps>"
}}

**IMPORTANT NOTES:**
- If JOB_DESC is empty, evaluate against JOB_TITLE_FALLBACK and mention this limitation in feedback
- Be specific about which skills/experiences led to each score
- Consider the CV_RUBRIC as additional guidance for evaluation
- Output ONLY valid JSON, no markdown formatting

---
**JOB_DESC:**
{job_desc}

**JOB_TITLE_FALLBACK:** 
{job_title}

**CV_TEXT:**
{cv}

**CV_RUBRIC (Additional Context):**
{rubric}
"""

PROMPT_PROJECT = """You are an expert code reviewer and project evaluator. Evaluate the candidate's project report using the structured scoring rubric below.

**EVALUATION FRAMEWORK:**
You must score each parameter on a 1-5 scale according to the specific criteria provided.

**PARAMETER 1: Correctness (Prompt & Chaining) (Weight: 30%)**
Description: Implements prompt design, LLM chaining, RAG context injection.
Scoring:
- 1 = Not implemented
- 2 = Minimal attempt
- 3 = Works partially
- 4 = Works correctly
- 5 = Fully correct + thoughtful design

**PARAMETER 2: Code Quality & Structure (Weight: 25%)**
Description: Clean, modular, reusable, tested.
Scoring:
- 1 = Poor
- 2 = Some structure
- 3 = Decent modularity
- 4 = Good structure + some tests
- 5 = Excellent quality + strong tests

**PARAMETER 3: Resilience & Error Handling (Weight: 20%)**
Description: Handles long jobs, retries, randomness, API failures.
Scoring:
- 1 = Missing
- 2 = Minimal
- 3 = Partial handling
- 4 = Solid handling
- 5 = Robust, production-ready

**PARAMETER 4: Documentation & Explanation (Weight: 15%)**
Description: README clarity, setup instructions, trade-off explanations.
Scoring:
- 1 = Missing
- 2 = Minimal
- 3 = Adequate
- 4 = Clear
- 5 = Excellent + insightful

**PARAMETER 5: Creativity/Bonus (Weight: 10%)**
Description: Extra features beyond requirements.
Scoring:
- 1 = None
- 2 = Very basic
- 3 = Useful extras
- 4 = Strong enhancements
- 5 = Outstanding creativity

**OUTPUT FORMAT (MUST be valid JSON):**
{{
  "correctness": <integer 1-5>,
  "code_quality_structure": <integer 1-5>,
  "resilience_error_handling": <integer 1-5>,
  "documentation_explanation": <integer 1-5>,
  "creativity_bonus": <integer 1-5>,
  "project_feedback": "<2-4 sentences explaining the scores, what was done well and what could be improved>"
}}

**IMPORTANT NOTES:**
- Evaluate against CASE_BRIEF requirements
- Use PROJECT_RUBRIC as additional evaluation guidance
- Be specific about which aspects of the code/project led to each score
- Output ONLY valid JSON, no markdown formatting

---
**CASE_BRIEF:**
{brief}

**REPORT_TEXT:**
{report}

**PROJECT_RUBRIC (Additional Context):**
{rubric}
"""

PROMPT_FINAL = """You are a hiring manager creating a final candidate evaluation summary.

You have been provided with detailed scores from CV and Project evaluations.

**YOUR TASK:**
Write a concise 3-5 sentence summary covering:
1. **Strengths**: What stands out positively (reference specific scores if notably high)
2. **Gaps/Concerns**: Any weaknesses or areas needing improvement (reference specific scores if notably low)
3. **Recommendation**: Overall assessment and hiring recommendation

**STYLE GUIDELINES:**
- Be direct and professional
- Use specific data points (mention actual scores like "technical skills: 5/5" or "error handling: 2/5")
- Provide actionable insights
- Output plain text only (no JSON, no markdown, no bullet points)

---
**CV EVALUATION RESULTS:**
{cv_json}

**Calculated CV Match Rate:** {cv_match_rate} (0.0-1.0 scale)

**PROJECT EVALUATION RESULTS:**
{proj_json}

**Calculated Project Score:** {project_score} (1-5 scale)

---
**OUTPUT (3-5 sentence plain text summary):**
"""

def _join(chunks): 
    """Join chunks with separator, handle empty chunks gracefully."""
    valid_chunks = [c for c in chunks if c and c.strip()]
    if not valid_chunks:
        return ""
    return "\n---\n".join(valid_chunks)

@retry(
    stop=stop_after_attempt(3), 
    wait=wait_exponential(multiplier=1, min=2, max=10)
)
def _ask(llm: LLMClient, prompt: str, context: str = "") -> str:
    """Call LLM with retry logic."""
    try:
        logger.info(f"Calling LLM for {context}")
        response = llm.generate(prompt)
        logger.info(f"LLM response received for {context}, length: {len(response)}")
        return response
    except Exception as e:
        logger.error(f"LLM call failed for {context}: {str(e)}")
        raise

def _try_parse_json(s: str, field_name: str = "response") -> dict:
    """Robust JSON parsing with multiple fallback strategies."""
    if not s or not s.strip():
        logger.warning(f"Empty {field_name} string")
        return None
    
    s = s.strip()
        
    try:
        result = json.loads(s)
        logger.info(f"Successfully parsed {field_name} (direct)")
        return result
    except json.JSONDecodeError:
        pass    
    
    cleaned = s.replace("```json", "").replace("```", "").strip()
    if cleaned != s:
        try:
            result = json.loads(cleaned)
            logger.info(f"Successfully parsed {field_name} (markdown removal)")
            return result
        except json.JSONDecodeError:
            pass    
    
    start = s.find("{")
    end = s.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            result = json.loads(s[start : end + 1])
            logger.info(f"Successfully parsed {field_name} (object extraction)")
            return result
        except json.JSONDecodeError:
            pass
    
    logger.error(f"All parsing strategies failed for {field_name}")
    logger.debug(f"Raw content (first 500 chars): {s[:500]}")
    return None

def calculate_cv_match_rate(cv_json: dict) -> float:
    """
    Calculate weighted CV match rate according to rubric:
    - Technical Skills Match: 40%
    - Experience Level: 25%
    - Relevant Achievements: 20%
    - Cultural/Collaboration Fit: 15%
    
    Formula: Weighted Average (1-5) × 0.2 = 0.0-1.0 scale
    """
    weights = {
        "technical_skills_match": 0.40,
        "experience_level": 0.25,
        "relevant_achievements": 0.20,
        "cultural_collaboration_fit": 0.15
    }
    
    weighted_sum = 0.0
    for param, weight in weights.items():
        score = float(cv_json.get(param, 1))  
        
        score = max(1, min(5, score))
        weighted_sum += score * weight
        
    cv_match_rate = weighted_sum * 0.2
    
    logger.info(f"CV weighted average: {weighted_sum:.2f}, match rate: {cv_match_rate:.3f}")
    return round(cv_match_rate, 3)

def calculate_project_score(pj_json: dict) -> float:
    """
    Calculate weighted project score according to rubric:
    - Correctness: 30%
    - Code Quality & Structure: 25%
    - Resilience & Error Handling: 20%
    - Documentation & Explanation: 15%
    - Creativity/Bonus: 10%
    
    Returns: Weighted Average (1-5 scale)
    """
    weights = {
        "correctness": 0.30,
        "code_quality_structure": 0.25,
        "resilience_error_handling": 0.20,
        "documentation_explanation": 0.15,
        "creativity_bonus": 0.10
    }
    
    weighted_sum = 0.0
    for param, weight in weights.items():
        score = float(pj_json.get(param, 1))  
        
        score = max(1, min(5, score))
        weighted_sum += score * weight
    
    logger.info(f"Project weighted score: {weighted_sum:.2f}")
    return round(weighted_sum, 2)

def _validate_cv_result(cv_json: dict) -> tuple[bool, str]:
    """Validate CV evaluation result structure."""
    if not isinstance(cv_json, dict):
        return False, "Result is not a dictionary"
    
    required_fields = [
        "technical_skills_match",
        "experience_level", 
        "relevant_achievements",
        "cultural_collaboration_fit",
        "cv_feedback"
    ]
    
    for field in required_fields:
        if field not in cv_json:
            return False, f"Missing required field: '{field}'"
        
    numeric_fields = required_fields[:-1]  
    for field in numeric_fields:
        try:
            score = float(cv_json[field])
            if not (1 <= score <= 5):
                return False, f"{field} score {score} out of range [1, 5]"
        except (ValueError, TypeError):
            return False, f"{field} is not a valid number: {cv_json[field]}"
    
    return True, "Valid"

def _validate_project_result(pj_json: dict) -> tuple[bool, str]:
    """Validate project evaluation result structure."""
    if not isinstance(pj_json, dict):
        return False, "Result is not a dictionary"
    
    required_fields = [
        "correctness",
        "code_quality_structure",
        "resilience_error_handling",
        "documentation_explanation",
        "creativity_bonus",
        "project_feedback"
    ]
    
    for field in required_fields:
        if field not in pj_json:
            return False, f"Missing required field: '{field}'"
        
    numeric_fields = required_fields[:-1]  
    for field in numeric_fields:
        try:
            score = float(pj_json[field])
            if not (1 <= score <= 5):
                return False, f"{field} score {score} out of range [1, 5]"
        except (ValueError, TypeError):
            return False, f"{field} is not a valid number: {pj_json[field]}"
    
    return True, "Valid"

def run_job(job_id: str):
    """
    Run an evaluation job with weighted scoring based on rubric.
    
    Args:
        job_id: Primary key of the EvaluationJob to process
    """
    db: Session = SessionLocal()
    
    try:        
        job = db.get(EvaluationJob, job_id)
        if not job:
            logger.error(f"Job {job_id} not found")
            return
        
        logger.info(f"Starting evaluation job {job_id}")        
        
        job.status = JobStatus.PROCESSING
        db.add(job)
        db.commit()
        db.refresh(job)
                
        llm = LLMClient(
            model_name=settings.LLM_MODEL, 
            temperature=settings.LLM_TEMPERATURE
        )
                
        cv = db.get(UploadedFile, job.cv_id)
        rpt = db.get(UploadedFile, job.report_id)
        
        if not cv or not rpt:
            raise ValueError(f"Missing files: CV={cv is not None}, Report={rpt is not None}")
                
        logger.info(f"Extracting text from CV: {cv.file_path}")
        cv_text = extract_text(cv.file_path)
        
        logger.info(f"Extracting text from Report: {rpt.file_path}")
        rpt_text = extract_text(rpt.file_path)
                
        logger.info("Retrieving reference documents")
        job_desc = _join([d for d, _ in retrieve("backend job requirements", {"type": "job_desc"})])
        cv_rubric = _join([d for d, _ in retrieve("cv evaluation rubric", {"type": "cv_rubric"})])
        brief = _join([d for d, _ in retrieve("case study brief", {"type": "brief"})])
        proj_rubric = _join([d for d, _ in retrieve("project evaluation rubric", {"type": "project_rubric"})])
                
        job_title_fallback = job.job_title or "Backend Developer"
        if not job_desc.strip():
            job_desc = ""
            logger.warning("Job description is empty, using job title fallback")
                
        cv_prompt = PROMPT_CV.format(
            job_desc=job_desc, 
            job_title=job_title_fallback, 
            cv=cv_text[:15000],  
            rubric=cv_rubric[:5000]
        )
        cv_json_str = _ask(llm, cv_prompt, context="CV evaluation")
        cv_json = _try_parse_json(cv_json_str, "CV evaluation")
                
        if cv_json:
            is_valid, msg = _validate_cv_result(cv_json)
            if not is_valid:
                logger.error(f"CV result validation failed: {msg}")
                cv_json = None
                
        pj_prompt = PROMPT_PROJECT.format(
            brief=brief[:10000], 
            report=rpt_text[:15000], 
            rubric=proj_rubric[:5000]
        )
        pj_json_str = _ask(llm, pj_prompt, context="Project evaluation")
        pj_json = _try_parse_json(pj_json_str, "Project evaluation")
                
        if pj_json:
            is_valid, msg = _validate_project_result(pj_json)
            if not is_valid:
                logger.error(f"Project result validation failed: {msg}")
                pj_json = None        
        
        if cv_json is None or pj_json is None:
            raw = {
                "cv_raw": (cv_json_str or "")[:1000],
                "project_raw": (pj_json_str or "")[:1000],
                "cv_parsed": cv_json is not None,
                "project_parsed": pj_json is not None
            }
            err_msg = f"Failed to parse or validate LLM JSON response. Details: {json.dumps(raw, indent=2)}"
            logger.error(err_msg)
            
            job.status = JobStatus.FAILED
            job.error_message = err_msg
            db.add(job)
            db.commit()
            return        
        
        cv_match_rate = calculate_cv_match_rate(cv_json)
        project_score = calculate_project_score(pj_json)
        
        
        summary_prompt = PROMPT_FINAL.format(
            cv_json=json.dumps(cv_json, indent=2),
            cv_match_rate=cv_match_rate,
            proj_json=json.dumps(pj_json, indent=2),
            project_score=project_score
        )
        summary = _ask(llm, summary_prompt, context="Final summary")
          
        job.cv_match_rate = cv_match_rate
        job.cv_feedback = cv_json.get("cv_feedback", "")
        job.project_score = project_score
        job.project_feedback = pj_json.get("project_feedback", "")
        job.overall_summary = summary.strip()
        job.status = JobStatus.COMPLETED
        job.completed_at = datetime.utcnow()
                
        db.add(job)
        db.commit()
        
        logger.info(f"Job {job_id} completed - CV rate: {cv_match_rate}, Project: {project_score}")
        
    except Exception as e:
        logger.exception(f"Job {job_id} failed with exception")
        
        import traceback
        tb = traceback.format_exc()
        err_msg = tb[:4000]
        
        try:
            if job:
                job.status = JobStatus.FAILED
                job.error_message = err_msg
                db.add(job)
                db.commit()
        except Exception:
            logger.exception(f"Failed to update job {job_id} status")
    
    finally:
        db.close()