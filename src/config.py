import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass
class Config:
    gemini_api_key: str
    smtp_server: str
    smtp_port: int
    smtp_username: str
    smtp_password: str
    email_from: str
    email_to: str

    # Paths
    excel_path: str = "option2_job_links.xlsx"
    json_path: str = "option2_jobs.json"
    resume_path: str = "resume/candidate_resume.docx"
    screenshots_dir: str = "output/screenshots"
    resumes_dir: str = "output/resumes"


def load_config() -> Config:
    """Load configuration from .env file and environment variables."""
    env_path = Path(".env")
    if env_path.exists():
        load_dotenv(env_path)
    else:
        load_dotenv()

    return Config(
        gemini_api_key=_require_env("GEMINI_API_KEY"),
        smtp_server=os.getenv("SMTP_SERVER", "smtp.gmail.com"),
        smtp_port=int(os.getenv("SMTP_PORT", "587")),
        smtp_username=_require_env("SMTP_USERNAME"),
        smtp_password=_require_env("SMTP_PASSWORD"),
        email_from=_require_env("EMAIL_FROM"),
        email_to=_require_env("EMAIL_TO"),
        excel_path=os.getenv("EXCEL_PATH", "option2_job_links.xlsx"),
        json_path=os.getenv("JSON_PATH", "option2_jobs.json"),
        resume_path=os.getenv("RESUME_PATH", "resume/candidate_resume.docx"),
        screenshots_dir=os.getenv("SCREENSHOTS_DIR", "output/screenshots"),
        resumes_dir=os.getenv("RESUMES_DIR", "output/resumes"),
    )


def _require_env(key: str) -> str:
    """Get required env var or raise clear error."""
    value = os.getenv(key)
    if not value:
        raise ValueError(
            f"Missing required environment variable: {key}. "
            f"Copy .env.example to .env and fill in the values."
        )
    return value
