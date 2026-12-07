import copy

from jobfeed.feed import dedupe, fresher_feed, is_fresher, load, min_years, normalize_city


def test_normalize_city_case_whitespace_and_aliases():
    assert normalize_city("PUNE") == "Pune"
    assert normalize_city("  pune  ") == "Pune"
    assert normalize_city("bangalore") == "Bengaluru"
    assert normalize_city("BANGALORE") == "Bengaluru"
    assert normalize_city("  Gurgaon ") == "Gurugram"
    assert normalize_city("DELHI") == "New Delhi"
    assert normalize_city("navi   mumbai") == "Mumbai"
    assert normalize_city("hyderabad") == "Hyderabad"
    assert normalize_city("") == ""
    assert normalize_city("   ") == ""
    assert normalize_city(None) == ""


def test_min_years_ranges_and_text_variations():
    assert min_years("0–2 years") == 0
    assert min_years("0-2 yrs") == 0
    assert min_years("1-3 years") == 1
    assert min_years("2+ years") == 2
    assert min_years("3 years") == 3
    assert min_years("1.5 years") == 1.5
    assert min_years("0.5 years") == 0.5
    assert min_years("Fresher") == 0
    assert min_years("  Freshers welcome ") == 0
    assert min_years("Internship") == 0
    assert min_years("No experience required") == 0


def test_min_years_missing_or_non_numeric():
    assert min_years(None) is None
    assert min_years("") is None
    assert min_years("   ") is None
    assert min_years("Experience not specified") is None


def test_is_fresher_rules_and_missing_experience():
    assert is_fresher({"experience": "Fresher"}) is True
    assert is_fresher({"experience": "0-2 yrs"}) is True
    assert is_fresher({"experience": "1-3 years"}) is True
    assert is_fresher({"experience": "0.5 years"}) is True
    assert is_fresher({"experience": "1.5 years"}) is False
    assert is_fresher({"experience": "2+ years"}) is False
    assert is_fresher({"experience": "3-5 years"}) is False
    assert is_fresher({"experience": None}) is False
    assert is_fresher({}) is False


def test_dedupe_normalizes_fields_and_tracking_urls():
    jobs = [
        {
            "company": "Acme Labs",
            "title": "Data Analyst",
            "city": "Pune",
            "url": "https://Example.com/jobs/1/",
        },
        {
            "company": "  acme   labs ",
            "title": "DATA ANALYST",
            "city": "pune",
            "url": "https://example.com/jobs/1?utm_source=feed&utm_medium=social",
        },
        {
            "company": "Quanta AI",
            "title": "Frontend Developer",
            "city": "Bangalore",
            "url": "https://example.com/jobs/2?fbclid=abc123",
        },
        {
            "company": "Quanta AI",
            "title": "Frontend Developer",
            "city": "Bengaluru",
            "url": "https://example.com/jobs/2",
        },
    ]
    snapshot = copy.deepcopy(jobs)
    result = dedupe(jobs)
    assert len(result) == 2
    assert result[0]["company"] == "Acme Labs"
    assert result[1]["company"] == "Quanta AI"
    assert jobs == snapshot


def test_dedupe_keeps_genuinely_different_positions():
    jobs = [
        {
            "company": "Acme Labs",
            "title": "Data Analyst",
            "city": "Pune",
            "url": "https://example.com/jobs/1?id=10",
        },
        {
            "company": "Acme Labs",
            "title": "Backend Engineer",
            "city": "Pune",
            "url": "https://example.com/jobs/2?id=20",
        },
        {
            "company": "Acme Labs",
            "title": "Data Analyst",
            "city": "Mumbai",
            "url": "https://example.com/jobs/3",
        },
    ]
    assert len(dedupe(jobs)) == 3


def test_dedupe_handles_fragments_query_order_missing_urls_and_missing_fields():
    jobs = [
        {"company": "Acme", "title": "Analyst", "city": "Pune", "url": "https://x/1?b=2&a=1#top"},
        {"company": "Acme", "title": "Analyst", "city": "Pune", "url": "https://x/1/?a=1&b=2&utm_source=x"},
        {"company": "Beta", "title": "Engineer", "city": "Pune"},
        {"company": "Beta", "title": "Designer", "city": "Pune"},
        {"url": "https://x/unique-1"},
        {"url": "https://x/unique-2"},
    ]
    result = dedupe(jobs)
    assert len(result) == 5


def test_fresher_feed_on_real_dataset():
    raw = load("data/jobs.json")
    feed = fresher_feed(raw)
    assert len(feed) > 0
    assert all(is_fresher(job) for job in feed)
    assert all(job["city"] == normalize_city(job["city"]) for job in feed)
