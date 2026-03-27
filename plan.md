# Resume Agent — Project Plan

## Overview

An agentic AI workflow that processes job postings. For each job, the agent:

1. Opens the job URL in Playwright browser → captures full-page screenshot (handles failures gracefully)
2. Loads candidate resume (.docx) → sends to Gemini AI with job description → gets tailored resume
3. Generates tailored resume as PDF via python-docx + LibreOffice
4. Sends email per job with screenshot + tailored resume PDF attached

**Key idea:** Combines Option 1's Playwright browser automation with Option 2's AI resume tailoring into one unified pipeline.

## Directory Structure

```
resume-agent/
├── plan.md                         # This file
├── .env.example                    # Environment variable template
├── .gitignore
├── README.md
├── requirements.txt
├── setup.sh                        # One-command setup
├── src/
│   ├── __init__.py
│   ├── main.py                     # CLI entry point (argparse)
│   ├── config.py                   # .env loading + validation
│   ├── resume_builder.py           # Sample resume generator
│   ├── input/
│   │   ├── __init__.py
│   │   ├── models.py               # JobPosting, PipelineResult dataclasses
│   │   └── parser.py               # Excel + JSON parser, join on id
│   ├── browser/
│   │   ├── __init__.py
│   │   ├── screenshot_agent.py     # Playwright: visit URL, screenshot
│   │   └── scraper.py              # Scrape job details from single URL
│   ├── resume/
│   │   ├── __init__.py
│   │   ├── loader.py               # Read .docx → text
│   │   ├── tailor.py               # Gemini prompt → tailored content
│   │   └── generator.py            # Text → .docx → PDF
│   └── delivery/
│       ├── __init__.py
│       ├── email_sender.py         # SMTP with attachments
│       └── reporter.py             # Error summary + results formatting
├── ui/
│   └── app.py                      # Streamlit web UI
├── resume/
│   └── candidate_resume.docx       # Generated sample (Alex Morgan)
├── output/
│   ├── screenshots/                # Captured page screenshots
│   └── resumes/                    # Tailored resume PDFs
└── tests/
    ├── __init__.py
    └── test_parser.py              # 9 unit tests
```

## Pipeline Flow

```
For each of the 5 jobs:

  1. parser.py          → Load job data from Excel + JSON
  2. screenshot_agent.py → Playwright opens URL, captures screenshot
                           (if URL fails: log warning, continue)
  3. scraper.py         → (Single URL mode) Extract job details from page
  4. loader.py          → Load candidate_resume.docx as text
  5. tailor.py          → Gemini AI: job description + resume → tailored resume
  6. generator.py       → Write tailored text → .docx → PDF via LibreOffice
  7. email_sender.py    → Send email with screenshot + resume PDF attached
  8. reporter.py        → Log results, generate error summary
```

## Implementation Phases

### Phase 1 — Foundation (Config, Models, Parser) ✅
- `config.py` — Load .env, validate GEMINI_API_KEY, SMTP vars
- `input/models.py` — JobPosting, PipelineResult dataclasses
- `input/parser.py` — Read option2_job_links.xlsx + option2_jobs.json, join on id
- `main.py` — CLI entry point with argparse
- `.env.example`, `requirements.txt`, `.gitignore`
- `resume/candidate_resume.docx` — Sample resume for Alex Morgan
- `setup.sh`, `README.md`

### Phase 2 — Browser Automation ✅
- `browser/screenshot_agent.py` — Playwright: visit URL, full-page screenshot
- Handle DNS failures, SSL errors, timeouts, auth redirects gracefully
- Save screenshots to output/screenshots/
- `browser/scraper.py` — Extract job details from a single URL

### Phase 3 — Resume Processing ✅
- `resume/loader.py` — Read .docx with python-docx, extract text
- `resume/tailor.py` — Gemini API: send job desc + resume, get tailored content (3 retries)
- `resume/generator.py` — Write tailored text to .docx, convert to PDF via LibreOffice

### Phase 4 — Delivery ✅
- `delivery/email_sender.py` — SMTP: send email with attachments (screenshot + PDF)
- `delivery/reporter.py` — Format results summary, error report (OK/FAIL/WARN)

### Phase 5 — Orchestration ✅
- Wire all phases together in main.py
- Full pipeline: parse → screenshot → tailor → generate → deliver
- Per-job independence (one failure doesn't block others)
- setup.sh, README.md finalization

### Phase 6 — UI (Streamlit) ✅
- `ui/app.py` — Web UI with file uploads, config sidebar, progress bar
- Upload resume (.docx) or use sample
- Input: single job URL (scraped via Playwright) or Excel + JSON
- Real-time progress bar during processing
- Results display with download buttons for PDFs

### Phase 7 — Testing + Polish ✅
- `tests/test_parser.py` — 9 unit tests (all passing)
- README with full setup, usage, structure documentation
- plan.md updated with final state

## Dependencies

```
playwright>=1.40.0
google-generativeai>=0.4.0
python-docx>=1.1.0
openpyxl>=3.1.0
python-dotenv>=1.0.0
streamlit>=1.30.0
```

## Environment Variables

```bash
# Google Gemini API
GEMINI_API_KEY=

# Email SMTP
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=
SMTP_PASSWORD=
EMAIL_FROM=
EMAIL_TO=
```

## Error Handling Strategy

- Each job processed independently — one failure never blocks others
- URL fails → log warning, skip screenshot, continue with JSON data for tailoring
- Gemini API fails → retry 3x with exponential backoff, skip on permanent failure
- PDF conversion fails → fall back to .docx attachment
- Email fails → retry once, log error, continue to next job
- Pipeline summary: core pipeline (resume + email) determines OK/FAIL, screenshots are warnings

## Sample Resume (Alex Morgan)

Versatile software engineer resume covering all 5 role areas:
- Backend: Python, Go, REST APIs, PostgreSQL, Docker, CI/CD
- Frontend: React, TypeScript, CSS, accessibility, state management
- ML: PyTorch, data pipelines, ML models, feature engineering
- DevOps: AWS, Docker, Kubernetes, Terraform, monitoring
- Full-stack: Django + React, SQL, end-to-end feature ownership

## CLI Interface

```bash
python -m src.main                  # Full pipeline (default)
python -m src.main --screenshot     # Only capture screenshots
python -m src.main --tailor         # Only tailor resumes
python -m src.main --deliver        # Only send emails
python -m src.main --verbose        # Debug logging
python -m src.main --help           # Show usage
```

## Web UI

```bash
streamlit run ui/app.py             # Launch at http://localhost:8501
```

## What Makes This Stand Out

1. **Modular architecture** — Each stage independent, testable, runnable separately
2. **Browser automation** — Playwright for screenshots + web scraping
3. **Robust error handling** — Per-job isolation, retries, detailed error reports
4. **Real AI tailoring** — Gemini prompt engineering that produces meaningfully different resumes
5. **Professional output** — Clean PDFs, well-formatted emails with inline job info
6. **Clean codebase** — Type hints, dataclasses, logging, config separation
7. **One-command setup** — ./setup.sh does everything
8. **Web UI** — Streamlit with file uploads, progress bar, download buttons
9. **Unit tests** — 9 passing tests for parser and models
