from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "AI CV Evaluator"

    DATABASE_URL: str

    GEMINI_API_KEY: str

    CHROMA_API_KEY: str
    CHROMA_TENANT: str
    CHROMA_DATABASE: str
    RAG_COLLECTION: str

    EMBED_MODEL: str = "all-MiniLM-L6-v2"
    LLM_MODEL: str = "gemini-2.5-flash"
    LLM_TEMPERATURE: float = 0.0

    class Config:
        env_file = ".env"

settings = Settings()
