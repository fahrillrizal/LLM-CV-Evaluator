from sqlalchemy import Column, String, Float, Text, DateTime, Enum
from datetime import datetime
import enum
from app.db.base import Base

class JobStatus(str, enum.Enum):
    QUEUED="queued"
    PROCESSING="processing"
    COMPLETED="completed"
    FAILED="failed"

class EvaluationJob(Base):
    __tablename__ = "evaluation_jobs"

    id = Column(String, primary_key=True, index=True)
    job_title = Column(String, nullable=False)
    cv_id = Column(String, nullable=False)
    report_id = Column(String, nullable=False)
    status = Column(Enum(JobStatus), default=JobStatus.QUEUED, index=True)

    cv_match_rate = Column(Float)
    cv_feedback = Column(Text)
    project_score = Column(Float)
    project_feedback = Column(Text)
    overall_summary = Column(Text)

    error_message = Column(Text)
    retry_count = Column(String, default="0")
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    completed_at = Column(DateTime)
