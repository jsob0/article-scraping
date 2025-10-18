import asyncio
import logging
import typing

from playwright.async_api import Error as PlaywrightError
from playwright.async_api import async_playwright

if typing.TYPE_CHECKING:
    from playwright.async_api import Page

logger = logging.getLogger(__name__)


class PageException(Exception):
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)

        self.message = message
        self.status_code = status_code

    def __str__(self):
        status_code = "no status code" if self.status_code is None else self.status_code
        return f"{status_code}: {self.message}"


class PlaywrightFetcher:
    """
    A small asynchronous Playwright-based HTML fetcher for dynamically rendered pages.

    This class fetches fully rendered page HTML for single-page applications (SPA)
    or client-side-rendered (CSR) sites. It manages a Playwright Chromium browser
    context and is intended to be used as a context manager:

        with PlaywrightFetcher(...) as fetcher:
            html = fetcher.fetch(url)
    """

    def __init__(self, *, timeout: int = 10_000, max_retries: int = 3):
        self.timeout = timeout
        self.max_retries = max_retries

        self._playwright = None
        self._browser = None
        self._context = None

    async def __aenter__(self):
        logger.debug("Starting Playwright session...")

        try:
            self._playwright = await async_playwright().start()
            self._browser = await self._playwright.chromium.launch(headless=True)
            self._context = await self._browser.new_context()
            logger.debug("Playwright initialized successfully.")
        except Exception as e:
            logger.error("Failed to initialize Playwright: %s", e)
            await self._safe_close()
            raise

        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        logger.debug("Closing Playwright session...")
        await self._safe_close()

    async def _safe_close(self):
        for name, closer in [
            ("context", getattr(self._context, "close", None)),
            ("browser", getattr(self._browser, "close", None)),
            ("playwright", getattr(self._playwright, "stop", None)),
        ]:
            if not closer:
                continue
            try:
                await closer()
                logger.debug("Closed %s", name)
            except Exception as e:
                logger.warning("Failed to close %s: %s", name, e)

        self._context = self._browser = self._playwright = None

    async def _get_page_content(self, page: "Page", url: str):
        response = await page.goto(url, timeout=self.timeout, wait_until="networkidle")
        if not response:
            raise PageException("No response (possible redirect issue)")

        status_code = response.status
        if status_code >= 400:
            raise PageException(f"HTTP {status_code}", status_code)

        html_content = await page.content()

        content_length = int(response.headers.get("content-length", len(html_content)))
        logger.debug("Fetched %s (size: %d bytes)", url, content_length)

        return html_content, page.url

    async def fetch(self, url: str):
        for attempt in range(1, self.max_retries + 1):
            page = await self._context.new_page()

            try:
                logger.info("Fetching [%d/%d]: %s", attempt, self.max_retries, url)
                html_content, source_url = await self._get_page_content(page, url)
                logger.info("Successfully fetched: %s", source_url)
                return html_content, source_url
            except PageException as e:
                logger.warning("Page error (%s): %s", url, e)
                if e.status_code and e.status_code < 500:
                    raise
            except PlaywrightError as e:
                logger.warning("Playwright error: %s", e)
            except Exception as e:
                logger.exception("Unexpected error while fetching %s: %s", url, e)
                raise
            finally:
                await page.close()

            if attempt < self.max_retries:
                delay = 2 * attempt
                logger.debug("Retrying in %ds...", delay)
                await asyncio.sleep(delay)

        raise PageException(f"Failed to fetch {url} after {self.max_retries} attempts.")
