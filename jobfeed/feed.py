"""Tiny job feed for freshers. Read data/jobs.json, clean it, and filter it."""
from datetime import datetime
import json
import re
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

CITY_ALIASES = {
    "bangalore": "Bengaluru",
    "gurgaon": "Gurugram",
    "delhi": "New Delhi",
    "navi mumbai": "Mumbai",
}

_TRACKING_PARAMS = {
    "fbclid",
    "gclid",
    "mc_cid",
    "mc_eid",
    "msclkid",
    "ref",
    "source",
    "yclid",
}


def load(path="data/jobs.json"):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _clean_text(value):
    if not isinstance(value, str):
        return ""
    return " ".join(value.strip().split())


def normalize_city(city):
    c = _clean_text(city)
    if not c:
        return ""
    return CITY_ALIASES.get(c.lower(), c.title())


def min_years(experience):
    """Smallest number of years a post accepts. 'Fresher'/'Internship' = 0."""
    if not isinstance(experience, str):
        return None
    e = experience.strip().lower()
    if not e:
        return None
    if "fresher" in e or "intern" in e or "no experience" in e:
        return 0
    nums = re.findall(r"\d+(?:\.\d+)?", e)
    if not nums:
        return None
    parsed = [float(n) if "." in n else int(n) for n in nums]
    return min(parsed)


def is_fresher(job):
    """A post is for freshers if it accepts 0 or 1 years."""
    y = min_years(job.get("experience"))
    return y is not None and y <= 1


def _normalize_url(url):
    u = _clean_text(url)
    if not u:
        return ""
    parsed = urlparse(u)
    filtered_query = [
        (k, v)
        for k, v in parse_qsl(parsed.query, keep_blank_values=True)
        if not k.lower().startswith("utm_") and k.lower() not in _TRACKING_PARAMS
    ]
    filtered_query.sort()
    path = parsed.path.rstrip("/") or "/"
    return urlunparse((
        parsed.scheme.lower(),
        parsed.netloc.lower(),
        path,
        parsed.params,
        urlencode(filtered_query),
        "",
    ))


def dedupe(jobs):
    """Remove the same post listed twice (same company + title + city)."""
    seen_keys = set()
    seen_urls = set()
    out = []
    for j in jobs:
        key = (
            _clean_text(j.get("company")).lower(),
            _clean_text(j.get("title")).lower(),
            normalize_city(j.get("city")).lower(),
        )
        norm_url = _normalize_url(j.get("url"))
        has_identity = any(key)
        if (has_identity and key in seen_keys) or (norm_url and norm_url in seen_urls):
            continue
        if has_identity:
            seen_keys.add(key)
        if norm_url:
            seen_urls.add(norm_url)
        out.append(j)
    return out


def fresher_feed(jobs):
    return [dict(j, city=normalize_city(j.get("city"))) for j in dedupe(jobs) if is_fresher(j)]


def _posted_on_sort_key(job):
    raw = job.get("posted_on")
    if isinstance(raw, str):
        cleaned = raw.strip()
        if cleaned:
            try:
                parsed = datetime.fromisoformat(cleaned)
                return (True, parsed.replace(tzinfo=None))
            except ValueError:
                pass
    return (False, datetime.min)


def search(jobs, city=None, role_contains=None, fresher_only=True):
    """Filter jobs by city, title substring, and fresher eligibility, sorted newest first."""
    if not jobs:
        return []

    target_city = normalize_city(city) if city is not None else ""
    role_needle = _clean_text(role_contains).lower() if role_contains is not None else ""

    matches = []
    for job in jobs:
        if target_city and normalize_city(job.get("city")) != target_city:
            continue
        if role_needle:
            title = _clean_text(job.get("title")).lower()
            if role_needle not in title:
                continue
        if fresher_only and not is_fresher(job):
            continue
        matches.append(job)

    return sorted(matches, key=_posted_on_sort_key, reverse=True)
