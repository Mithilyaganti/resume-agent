"""Generate pipeline result reports and summaries."""
import logging
from src.input.models import JobPosting, PipelineResult

logger = logging.getLogger(__name__)


def create_results(
    jobs: list[JobPosting],
    screenshot_map: dict[str, str],
    resume_map: dict[int, str],
    email_sent_map: dict[int, bool],
) -> list[PipelineResult]:
    """Build PipelineResult list from pipeline outputs."""
    results = []

    for job in jobs:
        result = PipelineResult(
            job=job,
            screenshot_path=screenshot_map.get(job.url, ""),
            resume_path=resume_map.get(job.id, ""),
            email_sent=email_sent_map.get(job.id, False),
        )

        # Screenshot failures are warnings (fictional URLs are expected to fail)
        if not result.screenshot_path:
            result.add_error("Screenshot capture failed (URL may not exist)")

        # Resume and email failures are critical
        if not result.resume_path:
            result.add_error("Resume tailoring/generation failed")
        if not result.email_sent:
            result.add_error("Email delivery failed")

        results.append(result)

    return results


def print_summary(results: list[PipelineResult]) -> None:
    """Print a human-readable summary of all pipeline results."""
    total = len(results)
    screenshots_ok = sum(1 for r in results if r.screenshot_path)
    resumes_ok = sum(1 for r in results if r.resume_path)
    emails_ok = sum(1 for r in results if r.email_sent)
    core_ok = sum(1 for r in results if r.resume_path and r.email_sent)

    logger.info("=" * 60)
    logger.info("PIPELINE SUMMARY")
    logger.info("=" * 60)
    logger.info(f"  Jobs processed:   {total}")
    logger.info(f"  Screenshots:      {screenshots_ok}/{total}")
    logger.info(f"  Resumes:          {resumes_ok}/{total}")
    logger.info(f"  Emails sent:      {emails_ok}/{total}")
    logger.info(f"  Core pipeline OK: {core_ok}/{total}")
    logger.info("")

    for r in results:
        # Job is OK if resume was tailored and email was sent
        core_success = r.resume_path and r.email_sent
        status = "OK" if core_success else "FAIL"
        logger.info(f"  [{status}] {r.job.title} @ {r.job.company}")
        for err in r.errors:
            prefix = "WARN" if "Screenshot" in err else "ERR"
            logger.info(f"        [{prefix}] {err}")

    logger.info("=" * 60)
