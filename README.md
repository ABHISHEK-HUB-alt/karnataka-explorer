# Karnataka Explorer

A compact travel discovery and itinerary app for Karnataka, built with Flask, SQLite, Jinja, and vanilla JavaScript. Browse destinations by region and experience, open a detailed place guide, and save places into a private browser-session itinerary.

## Features

- Search destinations by name, district, description, and experience tags.
- Filter by Karnataka region and experience type.
- Destination detail pages with practical planning notes and official tourism links.
- Add and remove places from a session-scoped itinerary.
- CSRF tokens on itinerary mutations, parameterized SQL, and secure cookie defaults.
- Responsive layout with locally authored CSS artwork; no external image or map API keys are required.

## Run locally

Requires Python 3.11 or newer.

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m flask --app 'karnataka_explorer:create_app' run --debug
```

Open `http://127.0.0.1:5000`. The app creates its SQLite database and seeds the destination catalogue on startup. Set `SECRET_KEY` and `DATABASE_PATH` in the environment to override development defaults.

## Project structure

```text
karnataka_explorer/
  __init__.py       application factory, routes, and request protections
  database.py       SQLite connection and schema initialization
  data/places.json  curated destination catalogue
  static/           responsive styles and small interactions
  templates/        server-rendered pages and error states
```

## Deployment notes

Use a production WSGI server such as Gunicorn, set a unique high-entropy `SECRET_KEY`, set `COOKIE_SECURE=true` behind HTTPS, and point `DATABASE_PATH` at persistent storage. SQLite is a good fit for a small single-instance app; use a managed database before scaling to multiple instances. The itinerary is deliberately scoped to the visitor's browser session and does not require an account.

## Destination information

Destination descriptions and categories are editorial summaries. Confirm current access, weather, transport, and local guidance before travel. Source references: [Karnataka Tourism destinations](https://karnatakatourism.org/en/destinations/), [Hampi](https://karnatakatourism.org/en/destinations/hampi/), [Mysuru](https://karnatakatourism.org/en/destinations/mysuru/), [Coorg](https://karnatakatourism.org/en/destinations/coorg/), [Gokarna](https://karnatakatourism.org/en/destinations/gokarna/), and [Badami](https://karnatakatourism.org/en/destinations/badami/).

