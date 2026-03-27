import argparse
import logging
import sys

from src.input.parser import parse_jobs
from src.browser.screenshot_agent import capture_all_screenshots
from src.resume.loader import load_resume_text
from src.resume.tailor import tailor_resume
from src.resume.generator import generate_resume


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

    # Load base resume once
    try:
        resume_text = load_resume_text(resume_path)
    except FileNotFoundError as e:
        logger.error(f"Resume not found: {e}")
        return {}

    resume_map = {}

    for job in jobs:
        try:
            # Tailor with Gemini
            tailored_text = tailor_resume(resume_text, job, api_key)

            # Generate document
            final_path = generate_resume(tailored_text, job.title, job.company)
            logger.info(f"  OK [{job.id}]: {job.title} -> {final_path}")
            resume_map[job.id] = final_path

        except Exception as e:
            logger.error(f"  FAIL [{job.id}]: {job.title} -> {e}")
            resume_map[job.id] = ""

    return resume_map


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

    # Determine what to run
    run_all = not (args.screenshot or args.tailor or args.deliver)

    if args.screenshot or run_all:
        run_screenshots(jobs)

    if args.tailor or run_all:
        from src.config import load_config
        try:
            config = load_config()
            run_tailor(jobs, resume_path=config.resume_path, api_key=config.gemini_api_key)
        except ValueError as e:
            logger.error(f"Config error: {e}")
            logger.error("Set GEMINI_API_KEY in .env to use the tailor feature")
            if args.tailor:
                return 1

    if args.deliver or run_all:
        logger.info("Deliver phase not yet implemented (Phase 4)")

    logger.info("Done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
