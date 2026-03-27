import logging
from pathlib import Path
from dataclasses import dataclass

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

logger = logging.getLogger(__name__)

BROWSER_TIMEOUT = 15000  # 15 seconds per page


@dataclass
class ScreenshotResult:
    url: str
    screenshot_path: str = ""
    success: bool = False
    error: str = ""


def capture_screenshot(
    url: str,
    output_path: str,
    timeout: int = BROWSER_TIMEOUT,
) -> ScreenshotResult:
    """Visit a URL and capture a full-page screenshot.

    Handles DNS failures, timeouts, and auth redirects gracefully.
    Returns ScreenshotResult with path on success or error message on failure.
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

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

            logger.info(f"Opening: {url}")
            response = page.goto(url, wait_until="domcontentloaded", timeout=timeout)

            status = response.status if response else "no response"
            final_url = page.url
            logger.info(f"  Status: {status}, Final URL: {final_url}")

            # Check for auth redirects (e.g., login walls)
            if final_url != url and _is_auth_redirect(final_url):
                logger.warning(f"  Auth redirect detected: {final_url}")
                # Still capture — shows the login page as evidence

            # Wait a moment for any late-loading content
            page.wait_for_timeout(2000)

            page.screenshot(path=str(path), full_page=True)
            logger.info(f"  Screenshot saved: {path}")

            browser.close()

            return ScreenshotResult(
                url=url,
                screenshot_path=str(path),
                success=True,
            )

    except PlaywrightTimeout:
        error = f"Timeout after {timeout}ms loading {url}"
        logger.warning(f"  {error}")
        return ScreenshotResult(url=url, error=error)

    except Exception as e:
        error = _classify_error(str(e), url)
        logger.warning(f"  Failed: {error}")
        return ScreenshotResult(url=url, error=error)


def capture_all_screenshots(
    urls: list[str],
    output_dir: str = "output/screenshots",
) -> list[ScreenshotResult]:
    """Capture screenshots for multiple URLs independently.

    Each URL is processed in its own browser context — one failure
    never blocks the others.
    """
    results: list[ScreenshotResult] = []

    for i, url in enumerate(urls, 1):
        filename = _url_to_filename(url, i)
        output_path = str(Path(output_dir) / filename)
        result = capture_screenshot(url, output_path)
        results.append(result)

    success_count = sum(1 for r in results if r.success)
    logger.info(f"Screenshots: {success_count}/{len(results)} captured")
    return results


def _classify_error(error_msg: str, url: str) -> str:
    """Convert raw Playwright errors to human-readable messages."""
    msg = error_msg.lower()

    if "net::err_name_not_resolved" in msg or "dns" in msg:
        return f"DNS resolution failed — domain does not exist: {url}"
    if "cert" in msg or "ssl" in msg:
        return f"SSL certificate error — site may not exist or has invalid cert: {url}"
    if "net::err_connection_refused" in msg:
        return f"Connection refused: {url}"
    if "net::err_connection_timed_out" in msg:
        return f"Connection timed out: {url}"
    if "timeout" in msg:
        return f"Page load timed out: {url}"
    if "net::err_" in msg:
        return f"Network error loading {url}: {error_msg[:200]}"

    return f"Error loading {url}: {error_msg[:200]}"


def _is_auth_redirect(url: str) -> bool:
    """Check if URL looks like an auth/login redirect."""
    auth_indicators = ["login", "signin", "auth", "oauth", "accounts."]
    return any(indicator in url.lower() for indicator in auth_indicators)


def _url_to_filename(url: str, index: int) -> str:
    """Convert URL to a safe filename."""
    clean = url.replace("https://", "").replace("http://", "")
    clean = clean.replace("/", "_").replace("?", "_").replace("&", "_")
    clean = clean[:80]  # limit length
    return f"{index:02d}_{clean}.png"
