# SiteShot

Flask × Selenium Scraping

**English** | [日本語](README.ja.md)

![Site list](docs/screenshot.png)

![Error list](docs/errors.png)

![Login](docs/login.png)

The sites in the pictures are my own published apps.

A Flask web app that opens your own websites one by one with Selenium and lists a screenshot and the health of each.
I built it to take README screenshots and check that my published apps still work, in one go.

| | Stack |
|---|---|
| Web app | Python / Flask (Blueprint, sessions, Jinja2 templates) / SCSS |
| Crawling | Selenium (headless Chrome) |
| Data | SQLite |
| Tests | pytest (crawls a local test site with real Chrome) |
| Tooling | uv (Python 3.15) / python-dotenv (`.env`) |

## What it records

- **Screenshot**: a 1280×800 view at 2x resolution, downloadable as PNG.
- **HTTP status and load time**
- **Error log**: JavaScript errors and failed loads from the browser console.
- **Broken links**: checks up to the first 50 links on the page. Counts 404, 410, 5xx and failed connections.

Each site is marked as OK, warning (has logged errors or broken links) or failed to open. The UI is in Japanese.

The **error list** page gathers every problem from the last crawl, grouped by site: pages that failed to open, error logs and broken links. It can be filtered by kind, and each site can be crawled again from there.
A link that fails to connect is checked once more on its own with a longer timeout, so a slow server is not counted as a broken link.

## Why Selenium

Fetching the HTML of a page rendered with JavaScript shows neither its appearance nor its errors.
This app opens each page in a real browser and waits for animations and lazy content first. The wait is set per site.

## Project structure

```
app.py                     Creates the Flask app
controller/controllers.py  Routes (login, sites, error list, crawl, screenshots)
crawler.py                 Crawls with Selenium and judges the results
model/models.py            Login account (read from .env)
model/sites.py             Stores sites and results (SQLite)
templates/ static/         UI
tests/                     Tests
pyproject.toml uv.lock     Dependencies (uv)
.env.example               Settings template
```

## Getting started

Google Chrome and [uv](https://docs.astral.sh/uv/) are required. uv installs Python and the packages.

```bash
cp .env.example .env       # Windows: copy .env.example .env
uv sync
uv run app.py              # http://127.0.0.1:5000
```

Settings are read from `.env`.

| Name | Use |
|---|---|
| `FLASK_SECRET_KEY` | Signs sessions. Set it to keep sessions across restarts |
| `FLASK_DEBUG` | `1` turns on debug mode |
| `LOGIN_EMAIL` / `LOGIN_PASSWORD` | Login account (default: `demo@example.com` / `demo1234`) |

For apps that are not published, start them and register a URL such as `http://localhost:3000`.

```bash
uv run pytest
```

After editing the SCSS, rebuild the CSS with `npx sass --no-source-map static/scss/style.scss static/css/style.css`.

## Notes

- Register only sites you manage.
- This app is for local use. The server opens every registered URL, so do not expose it to the internet as is.
- Pages behind a login are not supported.
