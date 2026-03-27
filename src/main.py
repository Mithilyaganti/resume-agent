import argparse
import logging
import sys
from pathlib import Path

from src.input.parser import parse_jobs
from src.browser.screenshot_agent import capture_all_screenshots
from src.resume.loader import load_resume_text
from src.resume.tailor import tailor_resume
from src.resume.generator import generate_resume
from src.delivery.email_sender import send_job_email
from src.delivery.reporter import create_results, print_summary


def setup_logging(verbose: bool = False) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Resume Agent — AI-powered job application pipeline"
    )
    parser.add_argument(
        "--screenshot",
        action="store_true",
        help="Only capture screenshots of job postings",
    )
    parser.add_argument(
        "--tailor",
        action="store_true",
        help="Only tailor resumes using AI",
    )
    parser.add_argument(
        "--deliver",
        action="store_true",
        help="Only send emails with attachments",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable debug logging",
    )
    return parser.parse_args()


def run_screenshots(jobs) -> dict:
    """Capture screenshots for all job URLs. Returns url -> screenshot_path map."""
    logger = logging.getLogger(__name__)
    urls = [job.url for job in jobs]
    logger.info(f"Capturing screenshots for {len(urls)} jobs...")

    results = capture_all_screenshots(urls)
    screenshot_map = {}

    for result in results:
        if result.success:
            logger.info(f"  OK: {result.screenshot_path}")
            screenshot_map[result.url] = result.screenshot_path
        else:
            logger.warning(f"  FAIL: {result.error}")
            screenshot_map[result.url] = ""

    return screenshot_map


def run_tailor(jobs, resume_path: str, api_key: str) -> dict:
    """Tailor resume for each job. Returns job_id -> resume_path map."""
    logger = logging.getLogger(__name__)
    logger.info(f"Tailoring resumes for {len(jobs)} jobs...")

    try:
        resume_text = load_resume_text(resume_path)
    except FileNotFoundError as e:
        logger.error(f"Resume not found: {e}")
        return {}

    resume_map = {}

    for job in jobs:
        try:
            tailored_text = tailor_resume(resume_text, job, api_key)
            final_path = generate_resume(tailored_text, job.title, job.company)
            logger.info(f"  OK [{job.id}]: {job.title} -> {final_path}")
            resume_map[job.id] = final_path

        except Exception as e:
            logger.error(f"  FAIL [{job.id}]: {job.title} -> {e}")
            resume_map[job.id] = ""

    return resume_map


def _find_existing_resumes(jobs) -> dict:
    """Scan output/resumes/ for existing PDF/DOCX files matching job titles."""
    resume_dir = Path("output/resumes")
    resume_map = {}

    if not resume_dir.exists():
        return resume_map

    for job in jobs:
        # Look for files containing the company name (lowercase)
        company_clean = job.company.lower().replace(" ", "_")
        for ext in [".pdf", ".docx"]:
            matches = list(resume_dir.glob(f"*{company_clean}*{ext}"))
            # Also try matching by job title keywords
            if not matches:
                title_words = job.title.lower().split()
                for word in title_words:
                    if len(word) > 3:  # skip short words like "the", "and"
                        matches = list(resume_dir.glob(f"*{word}*{ext}"))
                        if matches:
                            break
            if matches:
                resume_map[job.id] = str(matches[0])
                break

    return resume_map


def _find_existing_screenshots(jobs) -> dict:
    """Scan output/screenshots/ for existing PNG files."""
    ss_dir = Path("output/screenshots")
    screenshot_map = {}

    if not ss_dir.exists():
        return screenshot_map

    for job in jobs:
        # Match by URL-based filename pattern
        for png in ss_dir.glob("*.png"):
            if png.name == ".gitkeep":
                continue
            screenshot_map[job.url] = str(png)
            break  # just use first available screenshot

    return screenshot_map


def run_deliver(jobs, config, screenshot_map: dict, resume_map: dict) -> dict:
    """Send emails for all jobs. Returns job_id -> email_sent map.

    When resume_map is empty (standalone --deliver), scans output/resumes/ for existing files.
    """
    logger = logging.getLogger(__name__)

    # If resume_map is empty, find existing files on disk
    if not resume_map:
        resume_map = _find_existing_resumes(jobs)
    if not screenshot_map:
        screenshot_map = _find_existing_screenshots(jobs)

    logger.info(f"Sending emails for {len(jobs)} jobs...")

    email_sent_map = {}

    for job in jobs:
        resume_path = resume_map.get(job.id, "")
        screenshot_path = screenshot_map.get(job.url, "")

        if not resume_path:
            logger.warning(f"  SKIP [{job.id}]: No resume for {job.title}")
            email_sent_map[job.id] = False
            continue

        sent = send_job_email(
            job=job,
            resume_path=resume_path,
            screenshot_path=screenshot_path,
            smtp_server=config.smtp_server,
            smtp_port=config.smtp_port,
            smtp_username=config.smtp_username,
            smtp_password=config.smtp_password,
            email_from=config.email_from,
            email_to=config.email_to,
        )
        email_sent_map[job.id] = sent

    return email_sent_map


def main() -> int:
    args = parse_args()
    setup_logging(args.verbose)
    logger = logging.getLogger(__name__)

    logger.info("Resume Agent starting...")

    # Parse jobs
    try:
        jobs = parse_jobs()
        logger.info(f"Loaded {len(jobs)} jobs")
    except Exception as e:
        logger.error(f"Failed to parse jobs: {e}")
        return 1

    # Load config when needed
    config = None
    needs_config = args.tailor or args.deliver
    run_all = not (args.screenshot or args.tailor or args.deliver)
    if needs_config or run_all:
        from src.config import load_config
        try:
            config = load_config()
        except ValueError as e:
            logger.error(f"Config error: {e}")
            if args.tailor or args.deliver or run_all:
                return 1

    # Phase 1+2: Screenshots
    screenshot_map = {}
    if args.screenshot or run_all:
        screenshot_map = run_screenshots(jobs)

    if args.screenshot and not run_all:
        logger.info("Screenshot phase complete.")
        return 0

    # Phase 3: Tailor
    resume_map = {}
    if args.tailor or run_all:
        resume_map = run_tailor(jobs, config.resume_path, config.gemini_api_key)

    if args.tailor and not run_all:
        logger.info("Tailor phase complete.")
        return 0

    # Phase 4: Deliver
    email_sent_map = {}
    if args.deliver or run_all:
        email_sent_map = run_deliver(jobs, config, screenshot_map, resume_map)

    # Report
    if run_all:
        results = create_results(jobs, screenshot_map, resume_map, email_sent_map)
        print_summary(results)

    logger.info("Done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
