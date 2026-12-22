# Flask × Selenium Scraping

**English** | [日本語](README.ja.md)

![Site list](docs/screenshot.png)

The sites in the picture are samples.

A Flask web app that opens your own websites one by one with Selenium and lists a screenshot and the health of each.
I built it to take README screenshots and check that my published apps still work, in one go.

| | Stack |
|---|---|
| Web app | Python / Flask (Blueprint, sessions, Jinja2 templates) / SCSS |
| Crawling | Selenium (headless Chrome) |
| Data | SQLite |
| Tests | pytest (crawls a local test site with real Chrome) |

## What it records

- **Screenshot**: a 1280×800 view at 2x resolution, downloadable as PNG.
- **HTTP status and load time**
- **Error log**: JavaScript errors and failed loads from the browser console.
- **Broken links**: checks up to the first 50 links on the page. Counts 404, 410, 5xx and failed connections.

Each site is marked as OK, warning (has logged errors or broken links) or failed to open. The UI is in Japanese.

## Why Selenium

Fetching the HTML of a page rendered with JavaScript shows neither its appearance nor its errors.
This app opens each page in a real browser and waits for animations and lazy content first. The wait is set per site.

## Project structure

```
app.py                     Creates the Flask app
controller/controllers.py  Routes (login, sites, crawl, screenshots)
crawler.py                 Crawls with Selenium and judges the results
model/models.py            Demo login account
model/sites.py             Stores sites and results (SQLite)
templates/ static/         UI
tests/                     Tests
```

## Getting started

Google Chrome is required.

```bash
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt

python app.py              # http://127.0.0.1:5000
```

The demo login account is defined in `model/models.py`. Set `FLASK_SECRET_KEY` to keep sessions across restarts.
For apps that are not published, start them and register a URL such as `http://localhost:3000`.

```bash
pip install pytest
pytest
```

After editing the SCSS, rebuild the CSS with `npx sass --no-source-map static/scss/style.scss static/css/style.css`.

## Notes

- Register only sites you manage.
- This app is for local use. The server opens every registered URL, so do not expose it to the internet as is.
- Pages behind a login are not supported.
