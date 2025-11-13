from pydantic import BaseModel
from typing import Optional, Dict, Any

class EvaluateRequest(BaseModel):
    job_title: str
    cv_id: str
    report_id: str

class JobStatusResponse(BaseModel):
    id: str
    status: str
    result: Optional[Dict[str, Any]] = None
