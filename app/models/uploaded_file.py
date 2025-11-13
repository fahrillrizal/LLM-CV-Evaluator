from sqlalchemy import Column, String, DateTime
from datetime import datetime
from app.db.base import Base

class UploadedFile(Base):
    __tablename__ = "uploaded_files"

    id = Column(String, primary_key=True, index=True)
    filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    file_type = Column(String, default="pdf")
    uploaded_at = Column(DateTime, default=datetime.utcnow)
