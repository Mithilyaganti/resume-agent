# Resume Agent

AI-powered job application pipeline that automates resume tailoring for multiple job postings.

## What It Does

For each of 5 Nexus Systems job postings, the agent:

1. **Opens the job URL in Playwright** — captures a full-page screenshot (handles failures gracefully)
2. **Loads the candidate's resume** (.docx)
3. **Uses Google Gemini AI** to tailor the resume to each specific role
4. **Generates a tailored PDF** resume
5. **Sends an email** with the screenshot + tailored resume attached

## Tech Stack

- **Python 3.14** — core language
- **Playwright** — browser automation and screenshots
- **Google Gemini 2.0 Flash** — AI resume tailoring
- **python-docx** — resume document generation
- **LibreOffice** — DOCX to PDF conversion
- **SMTP** — email delivery

## Setup

```bash
# One-command setup
chmod +x setup.sh
./setup.sh

# Or manual:
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
python3 src/resume_builder.py
cp .env.example .env
# Edit .env with your API keys
```

## Usage

```bash
source venv/bin/activate

# Full pipeline
python -m src.main

# Only screenshots
python -m src.main --screenshot

# Only tailor resumes
python -m src.main --tailor

# Only send emails
python -m src.main --deliver

# Debug mode
python -m src.main --verbose
```

## Project Structure

```
resume-agent/
├── src/
│   ├── main.py                      # CLI entry point
│   ├── config.py                    # Environment config
│   ├── input/
│   │   ├── models.py                # Data models
│   │   └── parser.py                # Excel + JSON parser
│   ├── browser/
│   │   └── screenshot_agent.py      # Playwright automation
│   ├── resume/
│   │   ├── loader.py                # Load DOCX resume
│   │   ├── tailor.py                # LLM tailoring logic
│   │   └── generator.py             # PDF generation
│   └── delivery/
│       ├── email_sender.py          # Email delivery
│       └── reporter.py              # Error summary
├── resume/
│   └── candidate_resume.docx        # Sample resume
├── output/
│   ├── screenshots/                 # Captured screenshots
│   └── resumes/                     # Tailored resume PDFs
└── tests/
```

## Environment Variables

| Variable | Description |
|----------|-------------|
| `GEMINI_API_KEY` | Google Gemini API key |
| `SMTP_SERVER` | SMTP server (default: smtp.gmail.com) |
| `SMTP_PORT` | SMTP port (default: 587) |
| `SMTP_USERNAME` | Email username |
| `SMTP_PASSWORD` | Email password / app password |
| `EMAIL_FROM` | Sender email address |
| `EMAIL_TO` | Recipient email address |

## Error Handling

- Each job is processed independently — one failure never blocks others
- URL failures are logged and skipped (screenshot step)
- Gemini API calls retry 3x with exponential backoff
- PDF conversion falls back to .docx if LibreOffice fails
- Email sends retry once on failure

## Assumptions

- The 5 Nexus Systems job URLs are fictional/placeholder — Playwright will fail to load them, which demonstrates graceful error handling
- Gmail SMTP with App Password is used for email delivery
- LibreOffice is installed on the system for PDF conversion
- The sample resume (Alex Morgan) covers skills relevant to all 5 roles
