# Resume Agent

AI-powered job application pipeline that automates resume tailoring for multiple job postings. Combines Playwright browser automation with Google Gemini AI for intelligent resume customization.

## What It Does

For each job posting, the agent:

1. **Opens the job URL in Playwright** — captures a full-page screenshot (handles failures gracefully)
2. **Loads the candidate's resume** (.docx)
3. **Uses Google Gemini AI** to tailor the resume to each specific role
4. **Generates a tailored PDF** resume via python-docx + LibreOffice
5. **Sends an email** with the screenshot + tailored resume PDF attached

## Tech Stack

- **Python 3.14** — core language
- **Playwright** — browser automation, screenshots, web scraping
- **Google Gemini** — AI resume tailoring (gemini-3.1-flash-lite-preview)
- **python-docx** — resume document generation
- **LibreOffice** — DOCX to PDF conversion
- **SMTP** — email delivery
- **Streamlit** — web UI

## Quick Start

```bash
# Clone and setup
git clone <repo-url>
cd resume-agent
chmod +x setup.sh
./setup.sh

# Edit .env with your keys
cp .env.example .env
nano .env
```

### Get API Keys

| Key | Where | Free? |
|-----|-------|-------|
| `GEMINI_API_KEY` | [aistudio.google.com/apikey](https://aistudio.google.com/apikey) | Yes |
| Gmail App Password | Google Account → Security → 2FA → App Passwords | Yes |

## Usage

### CLI

```bash
source venv/bin/activate

# Full pipeline (screenshots + tailor + deliver)
python -m src.main

# Individual phases
python -m src.main --screenshot   # Only capture screenshots
python -m src.main --tailor       # Only tailor resumes
python -m src.main --deliver      # Only send emails

# Debug mode
python -m src.main --verbose
```

### Web UI

```bash
source venv/bin/activate
streamlit run ui/app.py
```

Opens at `http://localhost:8501`. Features:
- Upload your own resume (.docx)
- Choose input: single job URL or Excel + JSON
- Configure Gemini and SMTP in sidebar
- Real-time progress bar during processing
- Download tailored resumes from results

## Project Structure

```
resume-agent/
├── plan.md                         # Project plan
├── .env.example                    # Environment template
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
│   │   ├── models.py               # JobPosting, PipelineResult
│   │   └── parser.py               # Excel + JSON parser
│   ├── browser/
│   │   ├── __init__.py
│   │   ├── screenshot_agent.py     # Playwright screenshots
│   │   └── scraper.py              # Scrape job details from URL
│   ├── resume/
│   │   ├── __init__.py
│   │   ├── loader.py               # Read .docx → text
│   │   ├── tailor.py               # Gemini AI tailoring
│   │   └── generator.py            # Text → .docx → PDF
│   └── delivery/
│       ├── __init__.py
│       ├── email_sender.py         # SMTP email with attachments
│       └── reporter.py             # Pipeline result summary
├── ui/
│   └── app.py                      # Streamlit web UI
├── resume/
│   └── candidate_resume.docx       # Sample resume (Alex Morgan)
├── output/
│   ├── screenshots/                # Captured screenshots
│   └── resumes/                    # Tailored resume PDFs
└── tests/
    ├── __init__.py
    └── test_parser.py              # Unit tests (9 tests)
```

## Environment Variables

| Variable | Description |
|----------|-------------|
| `GEMINI_API_KEY` | Google Gemini API key |
| `SMTP_SERVER` | SMTP server (default: smtp.gmail.com) |
| `SMTP_PORT` | SMTP port (default: 587) |
| `SMTP_USERNAME` | Email username |
| `SMTP_PASSWORD` | Email app password |
| `EMAIL_FROM` | Sender email address |
| `EMAIL_TO` | Recipient email address |

## Error Handling

- Each job is processed independently — one failure never blocks others
- URL failures are logged as warnings and skipped (screenshot step)
- Gemini API calls retry 3x with exponential backoff
- PDF conversion falls back to .docx if LibreOffice fails
- Email sends retry once on failure
- Pipeline summary shows OK/FAIL/WARN status per job

## Testing

```bash
source venv/bin/activate
python tests/test_parser.py
```

9 unit tests covering:
- Excel parsing
- JSON parsing
- Excel + JSON join
- Missing data handling
- Dataclass models

## Sample Resume

The included `Alex Morgan` resume covers skills for all 5 Nexus Systems roles:
- Backend: Python, Go, REST APIs, PostgreSQL, Docker, CI/CD
- Frontend: React, TypeScript, CSS, accessibility, state management
- ML: PyTorch, data pipelines, feature engineering, MLflow
- DevOps: AWS, Docker, Kubernetes, Terraform, Prometheus, Grafana
- Full-stack: Django + React, SQL, end-to-end feature ownership

This gives Gemini enough material to produce meaningfully different tailored resumes per role.

## Design Decisions

| Decision | Choice | Why |
|----------|--------|-----|
| Language | Python | Best ecosystem for AI + browser + document automation |
| Browser | Playwright (sync) | Full-page screenshots, handles JS-heavy pages |
| LLM | Google Gemini Flash | Free tier, fast, good structured output |
| Resume gen | python-docx + LibreOffice | Reliable DOCX creation, server-side PDF conversion |
| Email | SMTP (Gmail) | Simple, no extra API keys needed |
| UI | Streamlit | Quick prototyping, file upload support, progress bars |
