from fastapi import APIRouter
from . import files, evaluate, jobs

router = APIRouter()
router.include_router(files.router, tags=["files"])
router.include_router(evaluate.router, tags=["evaluate"])
router.include_router(jobs.router, tags=["jobs"])
