from app.db.session import engine
from app.db.base import Base
from app.models.uploaded_file import UploadedFile
from app.models.evaluation_job import EvaluationJob


def init_tables() -> None:
    """Create database tables defined in SQLAlchemy models.

    This function is safe to call directly from a script. It avoids
    depending on a FastAPI `app` object so it can be used standalone.
    """
    Base.metadata.create_all(bind=engine)
    print("Database tables created")


if __name__ == "__main__":
    init_tables()
