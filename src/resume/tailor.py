"""Tailor resume content using Google Gemini AI."""
import logging
import time

import google.generativeai as genai

from src.input.models import JobPosting

logger = logging.getLogger(__name__)

MAX_RETRIES = 3
RETRY_BACKOFF = 2  # seconds, doubles each retry

TAILOR_PROMPT = """You are an expert resume writer. Your job is to tailor a candidate's resume to a specific job posting.

## Job Posting

**Title:** {title}
**Company:** {company}

**Description:**
{description}

**Requirements:**
{requirements}

**Nice to Have:**
{nice_to_have}

---

## Candidate's Current Resume

{resume_text}

---

## Instructions

Rewrite the candidate's resume to be tailored for this specific role. Follow these rules:

1. Keep the SAME structure (sections, headings) as the original resume
2. Reorder bullet points under each job to lead with the most relevant experience
3. Reframe accomplishments to emphasize skills matching this job's requirements
4. Adjust the summary to highlight alignment with this specific role
5. Keep ALL experience — do not remove jobs or projects, just reorder and reframe
6. Maintain factual accuracy — do not invent experience the candidate doesn't have
7. Keep the skills section but reorder to lead with the most relevant skills for this role
8. Return ONLY the resume text, no explanations or commentary

Return the tailored resume in plain text format with clear section headings."""


def tailor_resume(
    resume_text: str,
    job: JobPosting,
    api_key: str,
) -> str:
    """Use Gemini to tailor a resume for a specific job posting.

    Retries up to MAX_RETRIES with exponential backoff on failure.
    Returns the tailored resume text.
    """
    genai.configure(api_key=api_key)

    prompt = _build_prompt(resume_text, job)

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            logger.info(f"Tailoring resume for: {job.title} (attempt {attempt})")

            model = genai.GenerativeModel("gemini-3.1-flash-lite-preview")
            response = model.generate_content(prompt)

            if not response.text:
                raise ValueError("Empty response from Gemini")

            tailored = response.text.strip()
            logger.info(f"  Generated {len(tailored)} chars of tailored content")
            return tailored

        except Exception as e:
            wait = RETRY_BACKOFF * (2 ** (attempt - 1))
            logger.warning(f"  Gemini attempt {attempt} failed: {e}")
            if attempt < MAX_RETRIES:
                logger.info(f"  Retrying in {wait}s...")
                time.sleep(wait)
            else:
                raise RuntimeError(
                    f"Gemini failed after {MAX_RETRIES} attempts for {job.title}: {e}"
                )


def _build_prompt(resume_text: str, job: JobPosting) -> str:
    """Build the tailoring prompt from job data and resume text."""
    requirements = "\n".join(f"- {r}" for r in job.requirements)
    nice_to_have = "\n".join(f"- {n}" for n in job.nice_to_have) if job.nice_to_have else "None specified"

    return TAILOR_PROMPT.format(
        title=job.title,
        company=job.company,
        description=job.description,
        requirements=requirements,
        nice_to_have=nice_to_have,
        resume_text=resume_text,
    )
