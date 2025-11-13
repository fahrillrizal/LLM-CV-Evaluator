from pathlib import Path
import glob, os
from app.services.chroma_connection import get_collection
from app.services.pdf_utils import extract_text

REF = Path("data/reference")
TAGS = {
    "job_description": "job_desc",
    "case_study_brief": "brief",
    "cv_scoring_rubric": "cv_rubric",
    "project_scoring_rubric": "project_rubric",
}

def infer_type(basename: str) -> str:
    b = basename.lower()
    for k,v in TAGS.items():
        if k in b: return v
    return "other"

def chunk(text: str, size=1000, overlap=200):
    t = text.strip()
    for i in range(0, len(t), size - overlap):
        yield t[i:i+size]

def main():
    coll = get_collection()
    ids, docs, metas = [], [], []
    for pdf in glob.glob(str(REF / "*.pdf")):
        txt = extract_text(pdf)
        t = infer_type(os.path.basename(pdf))
        for idx, ch in enumerate(chunk(txt)):
            ids.append(f"{t}_{os.path.basename(pdf)}_{idx}")
            docs.append(ch)
            metas.append({"type": t, "source": os.path.basename(pdf)})
    if ids:
        coll.add(ids=ids, documents=docs, metadatas=metas)
        print(f"Inserted {len(ids)} chunks.")
    else:
        print("No docs found.")

if __name__ == "__main__":
    main()
