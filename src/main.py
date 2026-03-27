import argparse
import logging
import sys

from src.input.parser import parse_jobs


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


def main() -> int:
    args = parse_args()
    setup_logging(args.verbose)
    logger = logging.getLogger(__name__)

    logger.info("Resume Agent starting...")

    try:
        jobs = parse_jobs()
        logger.info(f"Loaded {len(jobs)} jobs:")
        for job in jobs:
            logger.info(f"  [{job.id}] {job.title} @ {job.company}")
            logger.info(f"       URL: {job.url}")
            logger.info(f"       Resume: {job.resume_path}")
    except Exception as e:
        logger.error(f"Failed to parse jobs: {e}")
        return 1

    logger.info("Phase 1 complete — parser working. Pipeline not yet implemented.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
