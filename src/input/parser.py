import json
import logging
from pathlib import Path

from openpyxl import load_workbook

from src.input.models import JobPosting

logger = logging.getLogger(__name__)


def parse_jobs(
    excel_path: str = "option2_job_links.xlsx",
    json_path: str = "option2_jobs.json",
) -> list[JobPosting]:
    """Parse job data from Excel and JSON, join on id, return list of JobPosting."""

    excel_jobs = _parse_excel(excel_path)
    json_jobs = _parse_json(json_path)

    json_lookup = {job["id"]: job for job in json_jobs}
    jobs: list[JobPosting] = []

    for excel_job in excel_jobs:
        job_id = excel_job["id"]
        json_data = json_lookup.get(job_id)

        if json_data is None:
            logger.warning(f"No JSON data found for job id {job_id}, skipping")
            continue

        job = JobPosting(
            id=job_id,
            title=json_data["title"],
            company=json_data["company"],
            url=json_data["url"],
            description=json_data["description"],
            requirements=json_data.get("requirements", []),
            nice_to_have=json_data.get("nice_to_have", []),
            resume_path=excel_job.get("resume_path", ""),
        )
        jobs.append(job)

    logger.info(f"Parsed {len(jobs)} jobs from {excel_path} + {json_path}")
    return jobs


def _parse_excel(excel_path: str) -> list[dict]:
    """Read Excel file, extract job rows."""
    path = Path(excel_path)
    if not path.exists():
        raise FileNotFoundError(f"Excel file not found: {excel_path}")

    wb = load_workbook(path, read_only=True)
    ws = wb.active
    if ws is None:
        wb.close()
        raise ValueError(f"Excel file has no active sheet: {excel_path}")

    rows = list(ws.iter_rows(values_only=True))
    wb.close()

    if len(rows) < 2:
        raise ValueError(f"Excel file has no data rows: {excel_path}")

    header = [str(c).strip().lower() if c else "" for c in rows[0]]

    jobs = []
    for row in rows[1:]:
        row_dict = dict(zip(header, row))
        job_id = row_dict.get("#") or row_dict.get("id")
        if job_id is None:
            continue
        jobs.append(
            {
                "id": int(str(job_id)),
                "title": str(row_dict.get("job title", "")).strip(),
                "company": str(row_dict.get("company", "")).strip(),
                "url": str(row_dict.get("url", "")).strip(),
                "resume_path": str(row_dict.get("resume path", "")).strip(),
            }
        )

    return jobs


def _parse_json(json_path: str) -> list[dict]:
    """Read JSON file, extract job list."""
    path = Path(json_path)
    if not path.exists():
        raise FileNotFoundError(f"JSON file not found: {json_path}")

    with open(path, "r") as f:
        data = json.load(f)

    return data.get("jobs", [])
