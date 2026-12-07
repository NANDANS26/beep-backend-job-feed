import json
import threading
import urllib.error
import urllib.request

import pytest

from jobfeed.feed import is_fresher, normalize_city
from jobfeed.server import create_server


@pytest.fixture(scope="module")
def api_base_url():
    server = create_server(host="127.0.0.1", port=0, data_path="data/jobs.json")
    host, port = server.server_address
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://{host}:{port}"
    finally:
        server.shutdown()
        server.server_close()


def _request(url, method="GET"):
    req = urllib.request.Request(url, method=method)
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, dict(resp.headers), json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers), json.loads(exc.read().decode("utf-8"))


def test_health_endpoint(api_base_url):
    status, headers, body = _request(f"{api_base_url}/health")
    assert status == 200
    assert headers["Content-Type"].startswith("application/json")
    assert body["status"] == "ok"
    assert body["jobs_loaded"] > 0


def test_get_jobs_all_fresher_sorted(api_base_url):
    status, headers, body = _request(f"{api_base_url}/jobs")
    assert status == 200
    assert headers["Content-Type"].startswith("application/json")
    assert body["count"] == len(body["jobs"])
    assert body["count"] > 0
    assert all(is_fresher(job) for job in body["jobs"])
    dates = [job["posted_on"] for job in body["jobs"]]
    assert dates == sorted(dates, reverse=True)


def test_get_jobs_city_pune(api_base_url):
    status, _, body = _request(f"{api_base_url}/jobs?city=Pune")
    assert status == 200
    assert body["count"] == len(body["jobs"]) > 0
    assert all(normalize_city(job["city"]) == "Pune" for job in body["jobs"])
    assert all(is_fresher(job) for job in body["jobs"])


def test_get_jobs_query_analyst(api_base_url):
    status, _, body = _request(f"{api_base_url}/jobs?q=analyst")
    assert status == 200
    assert body["count"] == len(body["jobs"]) > 0
    assert all("analyst" in job["title"].lower() for job in body["jobs"])
    assert all(is_fresher(job) for job in body["jobs"])


def test_get_jobs_city_pune_and_q_analyst(api_base_url):
    status, _, body = _request(f"{api_base_url}/jobs?city=Pune&q=analyst")
    assert status == 200
    assert body["count"] == len(body["jobs"]) > 0
    for job in body["jobs"]:
        assert normalize_city(job["city"]) == "Pune"
        assert "analyst" in job["title"].lower()
        assert is_fresher(job)
    dates = [job["posted_on"] for job in body["jobs"]]
    assert dates == sorted(dates, reverse=True)


def test_get_jobs_empty_results(api_base_url):
    status, _, body = _request(f"{api_base_url}/jobs?city=Atlantis")
    assert status == 200
    assert body == {"count": 0, "jobs": []}


def test_get_jobs_invalid_fresher_only(api_base_url):
    status, _, body = _request(f"{api_base_url}/jobs?fresher_only=maybe")
    assert status == 400
    assert "error" in body


def test_unknown_route_returns_404(api_base_url):
    status, headers, body = _request(f"{api_base_url}/unknown")
    assert status == 404
    assert headers["Content-Type"].startswith("application/json")
    assert "error" in body


def test_unsupported_method_returns_405(api_base_url):
    status, headers, body = _request(f"{api_base_url}/jobs", method="POST")
    assert status == 405
    assert headers.get("Allow") == "GET"
    assert "error" in body


def test_get_jobs_fresher_only_false_and_query_edge_cases(api_base_url):
    _, _, fresher_body = _request(f"{api_base_url}/jobs?city=Pune&q=analyst")
    status, _, all_body = _request(f"{api_base_url}/jobs?city=Pune&q=analyst&fresher_only=false")
    assert status == 200
    assert all_body["count"] >= fresher_body["count"]

    status_empty, _, empty_params_body = _request(f"{api_base_url}/jobs?city=&q=&fresher_only=")
    assert status_empty == 200
    assert empty_params_body["count"] > 0

    status_encoded, _, encoded_body = _request(f"{api_base_url}/jobs?city=New%20Delhi&q=data%20analyst")
    assert status_encoded == 200
    assert all(normalize_city(j["city"]) == "New Delhi" for j in encoded_body["jobs"])
    assert all("data analyst" in j["title"].lower() for j in encoded_body["jobs"])

    status_rep, _, rep_body = _request(f"{api_base_url}/jobs?city=Mumbai&city=Pune")
    assert status_rep == 200
    assert all(normalize_city(j["city"]) == "Pune" for j in rep_body["jobs"])


def test_api_serializes_unicode_cleanly():
    unicode_jobs = [
        {
            "id": "U1",
            "title": "Développeur Python",
            "company": "Café Tech",
            "city": "Pune",
            "experience": "Fresher",
            "posted_on": "2026-11-20",
            "url": "https://jobs.example.com/u1",
        }
    ]
    server = create_server(host="127.0.0.1", port=0, jobs=unicode_jobs)
    host, port = server.server_address
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        status, headers, body = _request(f"http://{host}:{port}/jobs?city=Pune")
        assert status == 200
        assert headers["Content-Type"] == "application/json; charset=utf-8"
        assert body["count"] == 1
        assert body["jobs"][0]["title"] == "Développeur Python"
    finally:
        server.shutdown()
        server.server_close()
