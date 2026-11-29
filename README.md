# Flask × Selenium Scraping

**English** | [日本語](README.ja.md)

A small Flask web app with a login page that shows a list of people loaded from an Excel file,
and a Selenium script that logs in to that page and scrapes the table.
The data in `persons.xlsx` is dummy data.

| | Stack |
|---|---|
| Web app | Python / Flask (Blueprint, sessions, Jinja2 templates) / SCSS |
| Data | openpyxl (reads `persons.xlsx`) |
| Scraping | Selenium (Chrome WebDriver) |

## How it works

1. **Login** (`/`): an email and password form. A random token is stored in the session and checked on submit.
2. **List** (`/main`): only for logged-in users. Shows ID, name, gender, prefecture and blood type from `persons.xlsx`.
3. **Logout** (`/logout`): clears the session.
4. **Scraping** (`selenium_test.py`): opens the app in Chrome, fills in the login form, submits it,
   and prints each table row as a dictionary.

## Project structure

```
app.py                  Flask app and blueprint registration
controller/controllers.py  Routes (login, list, logout)
model/models.py         Demo login account
load_excel.py           Reads persons.xlsx with openpyxl
selenium_test.py        Logs in and scrapes the table with Selenium
templates/              Jinja2 templates
static/                 SCSS and compiled CSS
```

## Getting started

```bash
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install flask openpyxl selenium webdriver-manager

python app.py              # http://127.0.0.1:5000
```

The demo login account is defined in `model/models.py`. Set `FLASK_SECRET_KEY` to keep sessions across restarts (a random key is used when it is unset).

With the app running, start the scraper in another terminal (Google Chrome is required):

```bash
python selenium_test.py
```
