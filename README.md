# AI CV Evaluator — README

Dokumentasi ini menjelaskan cara setup dan menjalankan project AI CV Evaluator. Panduan ditulis agar dapat diikuti dari awal (clone -> run) sampai aplikasi berjalan dengan sesuai.

Tech stack:
- Backend: FastAPI
- Database: Postgresql
- Vector DB / RAG: Chroma Cloud (chromadb CloudClient)
- LLM: Google Generative AI (gemini) via `google-generativeai` package
- Frontend: static HTML + JS di `app/static`

Prerequisites
- Python 3.11+
- PostgreSQL (atau database yang di-support oleh SQLAlchemy)
- Chroma Cloud account + API key 

Quick setup (macOS / Linux)

1) Clone repository

```bash
git clone <repo-url> your-folder
cd your-folder
```

2) Buat virtualenv dan install dependencies

Pastikan virtual environment (venv) aktif sebelum menjalankan perintah di bawah ini. Anda dapat mengaktifkannya dengan cara:

```bash
source venv/bin/activate
```

```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

3) Buat `.env` dari `.env.example` dan isi dengan sesuai

```bash
cp .env.example .env
# Edit .env dengan mengganti placeholder dengan data real
```

Important env variables (`.env`)
- DATABASE_URL — SQLAlchemy DB URL (Postgres recommended)
- GEMINI_API_KEY — API key for Google Generative AI (if used)
- CHROMA_API_KEY, CHROMA_TENANT, CHROMA_DATABASE — Chroma Cloud credentials
- RAG_COLLECTION — collection name used by the app 

4) Initialize database tables

Run init_db yang berfungsi untuk membuat tabel yang telah ditentukan di SQLAlchemy models:

```bash
# from project root
python3 -m scripts.init_db
```

5) Tambahkan file referensi untuk RAG

Taruh 1 atau lebih file pdf ke `data/reference/`. Nama file harus mencakup kata kunci supaya `scripts/ingest_documents.py` mengklasifikasi:

- job_description -> berisi "job_description" di nama file
- case_study_brief -> berisi "case_study_brief"
- cv_scoring_rubric -> berisi "cv_scoring_rubric"
- project_scoring_rubric -> berisi "project_scoring_rubric"

Contoh nama file (recommended):

- `job_description_backend_job_description.pdf`
- `case_study_brief_backend_case_study_brief.pdf`
- `cv_scoring_rubric_cv_scoring_rubric.pdf`
- `project_scoring_rubric_project_scoring_rubric.pdf`

Lalu run ingestion:

```bash
python3 -m scripts.ingest_documents.py
```

Output yang seharusnya dari command diatas: `Inserted N chunks.` or `No docs found.` (jika data/reference kosong)

6) Jalankan FastAPI server

```bash
uvicorn app.main:app --reload
```



Open the frontend at http://127.0.0.1:8000/ (the static `index.html` is served by the app)

Basic API usage (quick flow)

1. Upload files (multipart/form-data)

```bash
curl -v -F "cv=@/path/to/candidate_cv.pdf" -F "report=@/path/to/project_report.pdf" http://127.0.0.1:8000/api/v1/upload
# Response: {"cv_id": "...","report_id":"..."}
```

2. Create evaluation job (async background task)

```bash
curl -X POST -H "Content-Type: application/json" -d '{"job_title": "Backend engineer","cv_id":"<cv_id>","report_id":"<report_id>"}' http://127.0.0.1:8000/api/v1/evaluate
# Response: {"id": "...") , "status": "QUEUED" }
```

3. Poll result

```bash
curl http://127.0.0.1:8000/api/v1/result/<job_id>
# Jika Processing: {"id": "..","status":"QUEUED"}
# Ketika berhasil: meretur hasil cv_match_rate, project_score, feedbacks, overall_summary
```

File tersimpan di
- Candidate uploads (CVs, reports): `data/uploads/` (unique filenames like `<id>_<original-filename>`)
- Reference docs for RAG: `data/reference/` (used by `scripts/ingest_documents.py`)

Security & git

- Jangan sampai commit `.env` atau `data/uploads/`. Gunakan `.env.example` variable yang diminta dan masukkan nama file/folder ke `.gitignore` agar tidak terekspose.

Helpful commands summary

```bash
# create venv and install
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# copy .env and edit
cp .env.example .env
# fill values

# init DB
python3 -m scripts.init_db.py

# ingest reference PDFs
python3 -m scripts.ingest_documents.py

# run server
uvicorn app.main:app --reload
```
