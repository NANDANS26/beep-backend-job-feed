# Job Feed API

A lightweight Python job feed cleaner, search engine, and HTTP API built over `data/jobs.json` (325 fictional job postings). It normalizes city aliases, parses minimum experience requirements accurately, deduplicates listings across case/whitespace/tracking-parameter variants, and serves fresher-filtered search results newest-first.

## Problem Solved

1. **City normalization (`normalize_city`)**: Maps case-insensitive city aliases (`bangalore` -> `Bengaluru`, `gurgaon` -> `Gurugram`, `delhi` -> `New Delhi`, `navi mumbai` -> `Mumbai`) while trimming/collapsing whitespace and safely handling empty/null values.
2. **Experience parsing (`min_years`)**: Extracts the *minimum* required years from ranges (e.g. `0-2 yrs` -> `0`, `1-3 years` -> `1`, `1.5 years` -> `1.5`) and recognizes `Fresher`, `Internship`, and `No experience required` as `0`.
3. **Deduplication (`dedupe`)**: Removes duplicate postings by normalized `(company, title, city)` and normalized URL (ignoring `utm_*` and common tracking parameters, fragments, trailing slashes, and query ordering) without mutating input records.
4. **Search & HTTP API (`search`, `jobfeed/server.py`)**: Filters jobs by city, title substring (`q`), and fresher eligibility (`fresher_only=True` by default), sorted newest-first by `posted_on`.

## Technology Choices

- **Python 3.11+ standard library only** at runtime (`http.server.ThreadingHTTPServer`, `json`, `re`, `urllib.parse`, `datetime`).
- No external web framework or database is used; the 325-record JSON dataset is loaded, deduplicated (231 unique jobs, 164 fresher jobs), and normalized once at server startup.
- **`pytest`** is the only development/test dependency.

## Repository Structure

```text
.
├── data/
│   └── jobs.json              # Supplied 325-record dataset (unchanged)
├── jobfeed/
│   ├── __init__.py
│   ├── feed.py                # Core cleaning, deduplication, and search logic
│   └── server.py              # Standard-library HTTP API server
├── tests/
│   ├── test_feed.py           # Original supplied tests (unchanged)
│   ├── test_core_logic.py     # Unit tests for normalization, experience, dedupe
│   ├── test_search.py         # Unit tests for search()
│   └── test_api.py            # Live HTTP API integration tests
├── NOTES.md
├── Procfile                   # Deployment startup command (Render / Railway / Heroku)
├── pyproject.toml
├── README.md
└── .gitignore
```

## Setup & Installation

```bash
# Python 3.11+ required (zero runtime dependencies)
python -m pip install pytest
```

## Running the Tests

Both `pytest -q` and `python -m pytest -q` work out of the box (configured via `pyproject.toml`):

```bash
pytest -q
```

## Starting the API Server

```bash
python -m jobfeed.server --host 127.0.0.1 --port 8000
```

Options:
- `--host` (default: `127.0.0.1`; pass `0.0.0.0` in containerized/hosted environments)
- `--port` (default: `$PORT` environment variable, or `8000`)
- `--data` (default: `data/jobs.json`)

## API Endpoints

### `GET /health`

Returns server status and the number of deduplicated jobs loaded in memory:

```json
{"status": "ok", "jobs_loaded": 231}
```

### `GET /jobs`

Query parameters:
- `city` (optional): City name or alias (case-insensitive, e.g. `Pune`, `bangalore`).
- `q` (optional): Case-insensitive substring matched against job `title`.
- `fresher_only` (optional, default `true`): `true`/`1`/`yes` or `false`/`0`/`no`.

#### Example Request

```bash
curl "http://127.0.0.1:8000/jobs?city=Pune&q=analyst"
```

#### Example JSON Response (`200 OK`)

```json
{
  "count": 1,
  "jobs": [
    {
      "id": "J156",
      "title": "Data Analyst",
      "company": "Acme Labs",
      "city": "Pune",
      "experience": "0-2 yrs",
      "posted_on": "2026-11-13",
      "url": "https://jobs.example.com/156"
    }
  ]
}
```

#### Error Behaviour

- `400 Bad Request`: Invalid boolean value for `fresher_only` (`{"error": "Invalid 'fresher_only' query parameter; expected boolean"}`).
- `404 Not Found`: Unknown route (`{"error": "Not found"}`).
- `405 Method Not Allowed`: Unsupported HTTP method with `Allow: GET` header (`{"error": "Method not allowed"}`).

## Known Limitations

- `ThreadingHTTPServer` is intended for lightweight workloads and hiring evaluation; high-traffic production deployments should sit behind a reverse proxy or use an ASGI/WSGI server.
- No CORS headers are emitted by default; if a separate frontend origin consumes this API directly from a browser, add explicit `Access-Control-Allow-Origin` headers for that origin.
