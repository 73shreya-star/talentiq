# TalentIQ: Resume Screening Platform

**A full-stack resume screening system with separate recruiter and job seeker portals.** Upload resumes, compare them against a job description, see a transparent score breakdown, and keep a history of every screening.

> **Status:** local portfolio project. It runs on the developer's computer and is **not deployed**.

## Contents

1. [The problem](#1-the-problem)
2. [Key features](#2-key-features)
   - [Recruiter (HR) portal](#21-recruiter-hr-portal)
   - [Job seeker (candidate) portal](#22-job-seeker-candidate-portal)
3. [Screenshots](#3-screenshots)
4. [Technology stack](#4-technology-stack)
5. [System architecture](#5-system-architecture)
6. [Resume screening workflow](#6-resume-screening-workflow)
7. [Screening score methodology](#7-screening-score-methodology)
8. [Installation and setup (Windows)](#8-installation-and-setup-windows)
9. [Limitations](#9-limitations)
10. [Future improvements](#10-future-improvements)
11. [Skills demonstrated](#11-skills-demonstrated)
12. [Author](#12-author)

---

## 1. The problem

- **Recruiters** read many resumes for one role. This is slow and inconsistent.
- **Job seekers** rarely know how well their resume fits a specific job, or which skills to add.

TalentIQ compares resumes with a job description and explains each score, so a person can review the reasons. It supports hiring decisions; it does not make them.

---

## 2. Key features

### 2.1 Recruiter (HR) portal

| Feature | What it does |
|---|---|
| **Bulk upload** | Upload up to 50 PDF or DOCX resumes at once |
| **Job descriptions** | Paste a job description and add extra required skills |
| **Screening** | Analyse selected resumes, or all of them, against the same job |
| **Ranking** | Candidates ordered by score, with a reason for each position |
| **Comparison** | Side-by-side table of every candidate's score by part |
| **Shortlisting** | Mark candidates as *Shortlist*, *In review*, or *Not selected* |
| **Reports and history** | Download a PDF report, and reopen past screenings |

### 2.2 Job seeker (candidate) portal

| Feature | What it does |
|---|---|
| **Resume upload** | Upload your own resume (one at a time) |
| **Job check** | Paste a job description; your latest resume is analysed automatically |
| **Personal analysis** | Score breakdown, matching and missing skills, ATS checks, and suggestions |
| **History** | Reopen past analyses, or download them as PDFs |
| **Privacy** | You can see only your own resumes and analyses |

---

## 3. Screenshots

> Add the images to a `docs/screenshots/` folder in the repository before publishing. Until then, these links will appear broken.

| Landing page | Recruiter dashboard |
|---|---|
| ![Landing page](docs/screenshots/landing.png) | ![Recruiter dashboard](docs/screenshots/hr-dashboard.png) |

| Ranked results and comparison | Candidate analysis |
|---|---|
| ![Ranked results](docs/screenshots/hr-results.png) | ![Candidate analysis](docs/screenshots/candidate-analysis.png) |

*The preview cards on the landing page use labelled sample data for illustration. All results inside the app come from the backend.*

---

## 4. Technology stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 18, Vite, React Router, Lucide icons, plain CSS |
| **Backend** | Python, Flask, Flask-SQLAlchemy, Flask-JWT-Extended, Flask-CORS, ReportLab (PDF reports) |
| **Resume processing** | PyMuPDF (PDF text), python-docx (DOCX), Tesseract OCR via pytesseract (scanned PDFs) |
| **Machine learning** | Sentence Transformers, model `all-MiniLM-L6-v2`, for semantic text similarity |
| **Database** | SQLite for local use. A MySQL configuration is written but not tested |
| **Security** | Werkzeug password hashing, signed tokens with logout revocation, role checks, and per-user ownership checks |
| **Testing** | pytest with 157 automated tests |

---

## 5. System architecture

```
┌──────────────────┐   HTTP / JSON    ┌─────────────────────────┐
│  React website   │ ───────────────▶ │  Flask REST API         │
│  (Vite dev server)│ ◀─────────────── │  routes → services      │
└──────────────────┘                  └───────────┬─────────────┘
                                                  │
              ┌───────────────────────────────────┼───────────────────────────┐
              ▼                                   ▼                           ▼
   ┌────────────────────┐            ┌──────────────────────┐     ┌──────────────────────┐
   │ SQLite database    │            │ Resume processing    │     │ Local file storage   │
   │ users, resumes,    │            │ PyMuPDF · python-docx│     │ random file names,   │
   │ jobs, results,     │            │ OCR (Tesseract)      │     │ restricted access    │
   │ history, statuses  │            │ Screening engine     │     └──────────────────────┘
   └────────────────────┘            │ Sentence Transformers│
                                     │ PDF reports          │
                                     └──────────────────────┘
```

### 5.1 Code layout

- `backend/app/routes/`: web endpoints for authentication, resumes, jobs, and history
- `backend/app/services/`: parsing, job analysis, scoring, ranking, semantic similarity, reports
- `backend/app/models/`: database tables
- `frontend/src/pages/`: the screens for sign-in, dashboards, resumes, jobs, and history

---

## 6. Resume screening workflow

1. **Upload.** Each file is checked for type, size (10 MB maximum), and real file content, then stored under a random name.
2. **Read.** Text is extracted from the PDF or DOCX. If a PDF has almost no selectable text, the first 5 pages are read with OCR.
3. **Extract.** Fixed rules find the name, email, phone, skills (from a list of 98 with synonyms), education, experience, and projects.
4. **Understand the job.** The job description is split into required and preferred skills, using its headings and wording. Years of experience are read when stated.
5. **Score.** Five parts are scored and weighted (see below).
6. **Compare.** Semantic similarity is calculated and shown separately from the score.
7. **Rank and save.** Candidates are ranked with a reason for each position. Every screening is saved to history.
8. **Review.** Recruiters shortlist candidates and download reports. Candidates see only their own analysis.

---

## 7. Screening score methodology

Each part is scored from 0 to 100 and multiplied by its weight.

| Part | Weight | Measures |
|---|---:|---|
| Required skills | 35% | Share of required skills found in the resume |
| Preferred skills | 10% | Share of preferred skills found in the resume |
| Experience | 25% | Dated experience compared with the years the job asks for |
| Project relevance | 15% | Share of the job's technical skills mentioned in projects |
| ATS readiness | 15% | Seven structure checks on the extracted text |

**Overall score** = the sum of (part score × weight).

**Parts that can't be scored are left out**, and their weight is shared across the others. For example, a job with no stated years requirement doesn't score the experience part.

**Example** (from the test suite): required 100, preferred 100, experience 80, projects 40, ATS 85.7 gives 35 + 10 + 20 + 6 + 12.9 = **83.9**.

Keyword overlap is shown for information only and is not part of the score. Ties in ranking are ordered by name.

---

## 8. Installation and setup (Windows)

Requirements: **Python 3.14** and **Node.js 24** were used for testing.

### 8.1 Backend

Run these in Command Prompt:

```
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
set DATABASE_URL=sqlite:///dev.db
python -c "from app import create_app; from app.extensions import db; app = create_app(); app.app_context().push(); db.create_all()"
python run.py
```

Keep this window open. The API runs at `http://127.0.0.1:5000`.

> The `set` command lasts only for that window. In a new window, run `.venv\Scripts\activate` and `set DATABASE_URL=sqlite:///dev.db` again before `python run.py`.

### 8.2 Frontend

Run these in a second Command Prompt:

```
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

### 8.3 Optional features

- **Scanned PDFs:** install Tesseract OCR from the UB Mannheim builds (github.com/UB-Mannheim/tesseract/wiki) into the default folder `C:\Program Files\Tesseract-OCR`.
- **Semantic similarity:** the first run downloads the model (about 90 MB). To turn it off, run `set SEMANTIC_ENABLED=0` before `python run.py`.

### 8.4 Running the tests

```
cd backend
python -m pytest -q
```

### 8.5 Resetting local data

**Reset local data:** `python reset_demo_data.py` (asks you to type `YES`).

---

## 9. Limitations

- **Rule-based screening.** Skills come from a fixed list of 98, so a skill outside the list isn't detected.
- **Scanned files.** OCR accuracy depends on the scan quality, and only the first 5 pages are read.
- **Dates.** Experience counts only when the dates are clear.
- **Semantic similarity** measures wording and topic similarity. It doesn't understand a resume the way a person does.
- **No AI resume analyzer or AI summary** yet.
- **Not deployed.** Deployment files exist but have not been used.
- **Security for public use:** no login-attempt limit, no password reset, no email verification, and no account deletion.
- **Database:** the MySQL configuration is untested, and migrations are not set up.

---

## 10. Future improvements

These are planned, not built:

- AI resume analysis and summaries, with a clear label on any AI-generated content
- Login-attempt limits, password reset, email verification, and account deletion
- Database migrations and a tested MySQL deployment
- Automated tests for the frontend
- A larger, editable skill list
- A Profile and Settings page

---

## 11. Skills demonstrated

- **Full-stack development:** a React single-page application connected to a Flask REST API
- **API design:** authenticated routes, consistent error responses, and role-based access
- **Database design:** SQLAlchemy models with relationships, unique constraints, and cascading deletes
- **Security:** salted password hashing, signed tokens with revocation, and ownership checks on every query
- **File handling:** validation of real file content, random storage names, and OCR for scanned documents
- **Text processing:** rule-based extraction, synonym matching, and whole-word matching
- **Machine learning in practice:** using a pretrained embedding model and cosine similarity
- **Testing:** 157 automated tests covering business rules, access control, and PDF output
- **Engineering practice:** clear separation of routes, services, and models, plus configuration through environment variables

---

## 12. Author

Built by **Shreya**, BTech IT student.
