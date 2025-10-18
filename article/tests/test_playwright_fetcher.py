from unittest.mock import AsyncMock, MagicMock

import pytest

from ..services.playwright_fetcher import PageException, PlaywrightFetcher

REDIRECT_URL = "https://example.com"
FINAL_URL = "https://finalurl.com"
HTML_CONTENT = "<html>ok</html>"


@pytest.mark.asyncio
async def test_fetch_success():
    mock_page = AsyncMock()
    mock_page.goto.return_value = MagicMock(status=200)
    mock_page.content.return_value = HTML_CONTENT
    mock_page.url = FINAL_URL

    mock_context = AsyncMock()
    mock_context.new_page.return_value = mock_page

    fetcher = PlaywrightFetcher()
    fetcher._context = mock_context

    result_html, result_url = await fetcher.fetch(REDIRECT_URL)

    assert result_html == HTML_CONTENT
    assert result_url == FINAL_URL
    mock_page.close.assert_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "status_code",
    [
        401,
        403,
        404,
    ],
)
async def test_fetch_http_error_raises(status_code):
    mock_page = AsyncMock()
    mock_page.goto.return_value = MagicMock(status=status_code)

    mock_context = AsyncMock()
    mock_context.new_page.return_value = mock_page

    fetcher = PlaywrightFetcher(max_retries=1)
    fetcher._context = mock_context

    with pytest.raises(PageException) as exc:
        await fetcher.fetch(REDIRECT_URL)

    assert exc.value.status_code == status_code
    mock_page.close.assert_awaited()


@pytest.mark.slow
@pytest.mark.asyncio
@pytest.mark.parametrize(
    "status_codes",
    [(500, 501, 200), (500, 200), (200,)],
)
async def test_fetch_retry_on_error(status_codes):
    mock_page = AsyncMock()
    mock_page.goto.side_effect = [MagicMock(status=code) for code in status_codes]
    mock_page.content.return_value = HTML_CONTENT
    mock_page.url = FINAL_URL

    mock_context = AsyncMock()
    mock_context.new_page.return_value = mock_page

    fetcher = PlaywrightFetcher(max_retries=len(status_codes))
    fetcher._context = mock_context

    result_html, result_url = await fetcher.fetch(REDIRECT_URL)

    assert result_html == HTML_CONTENT
    assert result_url == FINAL_URL
    assert mock_page.goto.await_count == len(status_codes)
    mock_page.close.assert_awaited()
