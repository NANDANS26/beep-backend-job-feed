"""Lightweight standard-library HTTP API for the job feed."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from urllib.parse import parse_qs, urlparse

from jobfeed.feed import dedupe, load, normalize_city, search


def load_clean_jobs(path="data/jobs.json"):
    """Load, deduplicate, and normalize city names for the dataset once."""
    return [
        dict(job, city=normalize_city(job.get("city")))
        for job in dedupe(load(path))
    ]


def _parse_bool(raw, default=True):
    if raw is None or raw == "":
        return default
    val = raw.strip().lower()
    if val in {"true", "1", "yes"}:
        return True
    if val in {"false", "0", "no"}:
        return False
    raise ValueError(f"Invalid boolean value: {raw!r}")


class _HTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


def make_handler(jobs):
    """Create a request handler class bound to an in-memory jobs list."""

    class JobsRequestHandler(BaseHTTPRequestHandler):
        def _send_json(self, status_code, payload, extra_headers=None):
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            if extra_headers:
                for key, value in extra_headers.items():
                    self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body)

        def _method_not_allowed(self):
            self._send_json(
                405,
                {"error": "Method not allowed"},
                extra_headers={"Allow": "GET"},
            )

        def do_GET(self):
            parsed = urlparse(self.path)
            path = parsed.path

            if path == "/health":
                self._send_json(200, {"status": "ok", "jobs_loaded": len(jobs)})
                return

            if path != "/jobs":
                self._send_json(404, {"error": "Not found"})
                return

            params = parse_qs(parsed.query, keep_blank_values=True)
            city = params.get("city", [None])[-1]
            q = params.get("q", [None])[-1]
            fresher_raw = params.get("fresher_only", [None])[-1]

            try:
                fresher_only = _parse_bool(fresher_raw, default=True)
            except ValueError:
                self._send_json(
                    400,
                    {"error": "Invalid 'fresher_only' query parameter; expected boolean"},
                )
                return

            results = search(
                jobs,
                city=city,
                role_contains=q,
                fresher_only=fresher_only,
            )
            self._send_json(200, {"count": len(results), "jobs": results})

        def do_POST(self):
            self._method_not_allowed()

        def do_PUT(self):
            self._method_not_allowed()

        def do_PATCH(self):
            self._method_not_allowed()

        def do_DELETE(self):
            self._method_not_allowed()

        def do_OPTIONS(self):
            self._method_not_allowed()

    return JobsRequestHandler


def create_server(host="127.0.0.1", port=8000, data_path="data/jobs.json", jobs=None):
    """Initialize dataset (if not provided) and return a ThreadingHTTPServer."""
    loaded_jobs = load_clean_jobs(data_path) if jobs is None else jobs
    handler_cls = make_handler(loaded_jobs)
    return _HTTPServer((host, port), handler_cls)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run the BEEP job feed HTTP API.")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("PORT", "8000")),
        help="Bind port (default: $PORT or 8000)",
    )
    parser.add_argument(
        "--data",
        default="data/jobs.json",
        help="Path to jobs JSON dataset (default: data/jobs.json)",
    )
    args = parser.parse_args(argv)

    server = create_server(host=args.host, port=args.port, data_path=args.data)
    host, port = server.server_address
    print(f"Serving job feed API on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
