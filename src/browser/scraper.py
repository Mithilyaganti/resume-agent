"""Scrape job details from a single URL using Playwright."""
import logging
from playwright.sync_api import sync_playwright

from src.input.models import JobPosting

logger = logging.getLogger(__name__)

PAGE_TIMEOUT = 20000


def scrape_job_from_url(url: str) -> JobPosting:
    """Visit a URL and extract job details using page content.

    Falls back to using URL + page title + visible text if structured
    data extraction fails.
    """
    logger.info(f"Scraping job details from: {url}")

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, channel="chromium")
            context = browser.new_context(
                viewport={"width": 1280, "height": 900},
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
            )
            page = context.new_page()
            page.goto(url, wait_until="domcontentloaded", timeout=PAGE_TIMEOUT)
            page.wait_for_timeout(2000)

            title = page.title()
            body_text = page.evaluate("() => document.body.innerText")
            browser.close()

    except Exception as e:
        logger.warning(f"Failed to scrape {url}: {e}")
        return JobPosting(
            id=1,
            title="Unknown Position",
            company="Unknown Company",
            url=url,
            description=f"Could not scrape job details from {url}. Error: {str(e)[:200]}",
            requirements=[],
            nice_to_have=[],
        )

    # Extract job info from page content
    title, company = _parse_title_and_company(title, url)
    description = body_text[:3000] if body_text else "No description available"

    return JobPosting(
        id=1,
        title=title,
        company=company,
        url=url,
        description=description,
        requirements=[],
        nice_to_have=[],
    )


def _parse_title_and_company(page_title: str, url: str) -> tuple[str, str]:
    """Try to extract job title and company from page title.

    Common patterns:
    - "Job Title - Company | Careers"
    - "Company - Job Title - Location"
    - "Job Title at Company"
    """
    title = page_title.strip()

    # Try common separators
    for sep in [" | ", " - ", " at ", " – "]:
        if sep in title:
            parts = [p.strip() for p in title.split(sep)]
            # Usually the job title comes first or second
            if len(parts) >= 2:
                return parts[0], parts[1]

    # Fallback: use page title as job title, extract company from URL
    company = _company_from_url(url)
    return title, company


def _company_from_url(url: str) -> str:
    """Extract company name from URL domain."""
    from urllib.parse import urlparse

    domain = urlparse(url).netloc
    # Remove www. and common subdomains
    for prefix in ["www.", "careers.", "jobs.", "boards.", "apply."]:
        if domain.startswith(prefix):
            domain = domain[len(prefix):]
    # Remove TLD
    domain = domain.split(".")[0]
    return domain.replace("-", " ").title()
