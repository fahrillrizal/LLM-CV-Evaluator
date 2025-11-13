from fastapi import APIRouter, UploadFile, File, Depends
from sqlalchemy.orm import Session
from pathlib import Path
from app.core.deps import get_db
from app.models.uploaded_file import UploadedFile
from app.utils.id import new_id

router = APIRouter()

@router.post("/upload")
async def upload(
    cv: UploadFile = File(...),
    report: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    base = Path("data/uploads")
    base.mkdir(parents=True, exist_ok=True)

    async def _save(f: UploadFile) -> str:
        fid = new_id()
        path = base / f"{fid}_{f.filename}"
        with path.open("wb") as w:
            w.write(await f.read())
        rec = UploadedFile(id=fid, filename=f.filename, file_path=str(path), file_type="pdf")
        db.add(rec)
        return fid

    cv_id = await _save(cv)
    report_id = await _save(report)
    db.commit()
    return {"cv_id": cv_id, "report_id": report_id}
