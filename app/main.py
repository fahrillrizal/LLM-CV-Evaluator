from fastapi import FastAPI
from app.api.v1.router import router as v1
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="AI CV Evaluator", version="1.0.0")
app.include_router(v1, prefix="/api/v1")

app.mount("/", StaticFiles(directory="app/static", html=True), name="static")
