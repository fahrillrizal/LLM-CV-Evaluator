from fastapi import APIRouter, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from app.core.deps import get_db
from app.schemas.jobs import EvaluateRequest
from app.models.evaluation_job import EvaluationJob, JobStatus
from app.utils.id import new_id
from app.services.evaluation_service import run_job
from app.db.session import SessionLocal

router = APIRouter()

@router.post("/evaluate")
def evaluate(payload: EvaluateRequest, bg: BackgroundTasks, db: Session = Depends(get_db)):
    job = EvaluationJob(
        id=new_id(),
        job_title=payload.job_title,
        cv_id=payload.cv_id,
        report_id=payload.report_id,
        status=JobStatus.QUEUED,
    )
    db.add(job); db.commit()
    bg.add_task(run_job, job.id)
    return {"id": job.id, "status": job.status}
