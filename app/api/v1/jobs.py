from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.deps import get_db
from app.models.evaluation_job import EvaluationJob, JobStatus

router = APIRouter()

@router.get("/result/{job_id}")
def result(job_id: str, db: Session = Depends(get_db)):
    job = db.get(EvaluationJob, job_id)
    if not job:
        return {"detail": "not found"}
    if job.status in (JobStatus.QUEUED, JobStatus.PROCESSING):
        return {"id": job.id, "status": job.status}
    resp = {
        "id": job.id,
        "status": job.status,
        "result": {
            "cv_match_rate": job.cv_match_rate,
            "cv_feedback": job.cv_feedback,
            "project_score": job.project_score,
            "project_feedback": job.project_feedback,
            "overall_summary": job.overall_summary,
        },
    }
    if job.status == JobStatus.FAILED and job.error_message:
        resp["error_message"] = job.error_message
    return resp
