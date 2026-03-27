"""Send emails with resume and screenshot attachments via SMTP."""
import logging
import smtplib
import time
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path

from src.input.models import JobPosting

logger = logging.getLogger(__name__)

MAX_RETRIES = 2


def send_job_email(
    job: JobPosting,
    resume_path: str,
    screenshot_path: str,
    smtp_server: str,
    smtp_port: int,
    smtp_username: str,
    smtp_password: str,
    email_from: str,
    email_to: str,
) -> bool:
    """Send one email per job with tailored resume + screenshot attached.

    Returns True on success, False on failure.
    """
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            logger.info(f"  Sending email for: {job.title} (attempt {attempt})")

            msg = _build_email(job, resume_path, screenshot_path, email_from, email_to)

            with smtplib.SMTP(smtp_server, smtp_port, timeout=30) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(smtp_username, smtp_password)
                server.sendmail(email_from, [email_to], msg.as_string())

            logger.info(f"  Email sent to {email_to}")
            return True

        except Exception as e:
            logger.warning(f"  Email attempt {attempt} failed: {e}")
            if attempt < MAX_RETRIES:
                time.sleep(2)

    logger.error(f"  Email failed permanently for: {job.title}")
    return False


def _build_email(
    job: JobPosting,
    resume_path: str,
    screenshot_path: str,
    email_from: str,
    email_to: str,
) -> MIMEMultipart:
    """Build MIME email with HTML body and file attachments."""
    msg = MIMEMultipart()
    msg["From"] = email_from
    msg["To"] = email_to
    msg["Subject"] = f"Tailored Resume — {job.title} @ {job.company}"

    # HTML body
    body = f"""\
<html>
<body style="font-family: Arial, sans-serif; color: #333;">
<h2>{job.title} @ {job.company}</h2>
<p><strong>Job URL:</strong> <a href="{job.url}">{job.url}</a></p>
<p><strong>Description:</strong> {job.description}</p>
<h3>Requirements:</h3>
<ul>
{"".join(f"<li>{r}</li>" for r in job.requirements)}
</ul>
{"<h3>Nice to Have:</h3><ul>" + "".join(f"<li>{n}</li>" for n in job.nice_to_have) + "</ul>" if job.nice_to_have else ""}
<hr>
<p><em>Tailored resume and job page screenshot attached.</em></p>
</body>
</html>
"""
    msg.attach(MIMEText(body, "html"))

    # Attach resume PDF (or docx)
    if resume_path and Path(resume_path).exists():
        _attach_file(msg, resume_path)

    # Attach screenshot
    if screenshot_path and Path(screenshot_path).exists():
        _attach_file(msg, screenshot_path)

    return msg


def _attach_file(msg: MIMEMultipart, file_path: str) -> None:
    """Attach a file to the email message."""
    path = Path(file_path)
    ext = path.suffix.lower()

    mime_types = {
        ".pdf": "application/pdf",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".png": "image/png",
        ".jpg": "image/jpeg",
    }
    content_type = mime_types.get(ext, "application/octet-stream")
    main_type, sub_type = content_type.split("/", 1)

    with open(path, "rb") as f:
        part = MIMEBase(main_type, sub_type)
        part.set_payload(f.read())

    encoders.encode_base64(part)
    part.add_header("Content-Disposition", f"attachment; filename={path.name}")
    msg.attach(part)
