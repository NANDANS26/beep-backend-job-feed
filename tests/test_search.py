import copy

from jobfeed.feed import is_fresher, load, normalize_city, search


SAMPLE_JOBS = [
    {
        "id": "1",
        "title": "Junior Data Analyst",
        "company": "Acme Labs",
        "city": "pune",
        "experience": "0-2 yrs",
        "posted_on": "2026-11-10",
    },
    {
        "id": "2",
        "title": "Senior Data Analyst",
        "company": "Acme Labs",
        "city": "Pune",
        "experience": "3-5 years",
        "posted_on": "2026-11-25",
    },
    {
        "id": "3",
        "title": "Business Analyst",
        "company": "Kite Finance",
        "city": "PUNE",
        "experience": "Fresher",
        "posted_on": "2026-11-20",
    },
    {
        "id": "4",
        "title": "Frontend Developer",
        "company": "Quanta AI",
        "city": "bangalore",
        "experience": "1-3 years",
        "posted_on": "2026-11-22",
    },
    {
        "id": "5",
        "title": None,
        "company": "Missing Fields Co",
        "city": None,
        "experience": "Fresher",
        "posted_on": "not-a-date",
    },
]


def test_search_default_fresher_only_and_newest_first():
    results = search(SAMPLE_JOBS)
    assert [j["id"] for j in results] == ["4", "3", "1", "5"]
    assert all(is_fresher(j) for j in results)


def test_search_city_only_with_alias_and_case():
    results = search(SAMPLE_JOBS, city="Bengaluru")
    assert [j["id"] for j in results] == ["4"]

    pune_results = search(SAMPLE_JOBS, city="  PUNE ")
    assert [j["id"] for j in pune_results] == ["3", "1"]


def test_search_role_only_case_insensitive_and_whitespace():
    results = search(SAMPLE_JOBS, role_contains="  ANALYST ")
    assert [j["id"] for j in results] == ["3", "1"]


def test_search_combined_city_and_role():
    results = search(SAMPLE_JOBS, city="Pune", role_contains="analyst")
    assert [j["id"] for j in results] == ["3", "1"]


def test_search_fresher_only_false_includes_experienced():
    results = search(SAMPLE_JOBS, city="Pune", role_contains="analyst", fresher_only=False)
    assert [j["id"] for j in results] == ["2", "3", "1"]


def test_search_empty_input_and_empty_results():
    assert search([]) == []
    assert search(SAMPLE_JOBS, city="Chennai") == []
    assert search(SAMPLE_JOBS, role_contains="Astronaut") == []


def test_search_does_not_mutate_input():
    snapshot = copy.deepcopy(SAMPLE_JOBS)
    _ = search(SAMPLE_JOBS, city="Pune", role_contains="analyst")
    assert SAMPLE_JOBS == snapshot


def test_search_on_real_dataset_pune_analyst():
    jobs = load("data/jobs.json")
    results = search(jobs, city="Pune", role_contains="analyst")
    assert len(results) > 0
    for job in results:
        assert normalize_city(job["city"]) == "Pune"
        assert "analyst" in job["title"].lower()
        assert is_fresher(job)
    dates = [job["posted_on"] for job in results]
    assert dates == sorted(dates, reverse=True)
