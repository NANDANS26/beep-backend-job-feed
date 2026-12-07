# Notes

- **What broke:** `normalize_city` matched `CITY_ALIASES` case-sensitively, `min_years` took the last number (`nums[-1]`) instead of the smallest, and `dedupe` compared raw strings without normalizing case, whitespace, city aliases, or URL tracking parameters.
- **What changed:** Fixed all three functions in `jobfeed/feed.py` (including decimal years and missing-field safety), added `search(jobs, city=None, role_contains=None, fresher_only=True)` sorted newest-first by `posted_on`, and exposed `GET /jobs` and `GET /health` via `jobfeed/server.py`.
- **What was avoided:** Avoided adding external web frameworks (FastAPI/Flask) or a database—Python's standard-library `ThreadingHTTPServer` and in-memory startup loading keep runtime dependencies at zero.
