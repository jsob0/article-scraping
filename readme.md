# Article Scraping

A simple system for scraping articles from websites and sharing them via a REST API.

## Dependency installation guide

1. Clone the repository:

```bash
$ git clone https://github.com/jsob0/article-scraping.git
$ cd article-scraping
```

2. Create a virtual environment:

```bash
$ python -m venv .venv
$ source .venv/bin/activate  # Linux/Mac
$ .venv\Scripts\activate     # Windows
```

3. Install the required dependencies:

```bash
$ pip install -r requirements.txt
```

4. After installing `playwright`, you may also need to download the browsers:

```bash
$ playwright install
```

Note: Installing Playwright downloads browser binaries (several hundred MB).

## Configuration

- The project reads the list of article URLs from the Django settings variable `ARTICLE_URLS`.
- You need to create an `.env` environment file with the necessary variables:
  - DEBUG
  - SECRET_KEY
  - DATABASE_URL (postgresql://\<username\>:\<password\>@\<domain\>:\<port\>/\<database name\>)

## Running the project

1. Apply database migrations:

```bash
$ python ./manage.py migrate
```

2. Start the development server:

```bash
$ python ./manage.py runserver
```

By default, the API will be available at `http://127.0.0.1:8000/`.

### Running the scraper

The scraper is available as a Django management command:

```bash
$ python ./manage.py scrape_articles
```

#### Command execution

1. It retrieves the list of URLs from the `ARTICLE_URLS` setting and fetches the HTML content using `article.services.playwright_fetcher.PlaywrightFetcher`.
   - The `playwright` library is used because some articles are Single-Page Applications or use Client-Side Rendering.
2. The article content is processed with the `newspaper4k` library and then saved or updated in the `Article` model.
   - `newspaper4k` extracts the main article text, ignoring irrelevant parts such as tables of contents or comments.
3. If the checksum (SHA256 of title + HTML + URL) changes, the existing record is updated.

## Running with Docker

You can also run the entire application using Docker without installing Python or Playwright manually. The container is configured to automatically run database migrations and scrape articles on startup.

1. Build the Docker image:

```bash
$ docker build -t article-scraping .
```

2. Run the container using Docker Compose:

```bash
$ docker compose up --build
```

When the container starts, it will automatically:

1. Apply database migrations (`python manage.py migrate`).
2. Scrape articles from the URLs defined in your `ARTICLE_URLS` setting (`python manage.py scrape_articles`).
3. Start the Django development server.

The API will be available at `http://127.0.0.1:8000/`.

## API - available endpoints

The base API path for articles is `/articles/`.

1. List of articles

- **URL:** GET /articles/
- **Description:** Returns a list of articles (fields: `pk`, `title`, `text_content`, `source_url`, `publish_date`).
- **Query parameters:**
  - `source` (optional) - filters articles whose `source_url` contains the given substring.
- **Example usage:**

```bash
$ curl -s "http://127.0.0.1:8000/articles/"

# filter by source
$ curl -s "http://127.0.0.1:8000/articles/?source=example.com"
```

- **Example response (JSON):**

```json
[
	{
		"pk": 1,
		"title": "Example title",
		"text_content": "Article content...",
		"source_url": "https://example.com/article/1",
		"publish_date": "2025-10-18T12:34:56Z"
	}
]
```

2. Article details

- **URL:** GET /articles/<pk>/
- **Description:** Returns full article data. Additional fields: `html_content`, `last_scraped_at`, `checksum`.
- **Example usage:**

```bash
$ curl -s "http://127.0.0.1:8000/articles/1/"
```

- **Example response (JSON):**`

```json
{
	"pk": 1,
	"title": "Example title",
	"text_content": "Article content...",
	"source_url": "https://example.com/article/1",
	"publish_date": "2025-10-18T12:34:56Z",
	"html_content": "<html>...</html>",
	"last_scraped_at": "2025-10-18T12:35:00Z",
	"checksum": "abcd1234..."
}
```

## Assumptions and limitations

- The list of article URLs is retrieved from the `ARTICLE_URLS` setting. The project does not include an interface for managing this list—it must be configured directly in Django settings.
  - Potential solution: Add a command-line argument to `articles.management.commands.scrape_articles.Command` allowing custom article URLs.
- Performance limitations when scraping large numbers of articles.
  - Potential solution: Use asynchronous fetching with `asyncio.Semaphore` to limit concurrent downloads. A queue (`asyncio.Queue`) could also be used as a buffer for articles waiting to be parsed, significantly speeding up the process.
- The `newspaper4k` library is used to extract publication dates from HTML.
  - Potential solution: Instead of relying on a library, extract dates from the URL, meta tags, JSON+LD, or `<time>` tag. Edge-case formats like “yesterday” or “2 days ago” can be parsed using the `dateparser` library, which automatically detects language.
- The scraper uses Playwright - it requires browser installation and a runtime environment with access to binaries.
- The `source_url` field is unique (set as `unique=True` in the `Article` model), preventing duplicate URLs.
- The checksum (SHA256) is used to detect content changes. If the checksum changes, the record is updated.
