import json
import os
import signal
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

notes = []

REQUESTS = Counter(
    "http_requests_total",
    "Requests served, by method, route and status code.",
    ["method", "route", "code"],
)

DURATION = Histogram(
    "http_request_duration_seconds",
    "Time to answer a request, in seconds.",
    ["method", "route"],
)

ROUTES = {"/", "/healthz", "/notes", "/metrics"}


class NotesHandler(BaseHTTPRequestHandler):
    def send_json(self, status, data):
        body = json.dumps(data).encode("utf-8")
        self.send_raw(status, body, "application/json")

    def send_raw(self, status, body, ctype):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def record_metrics(self, method, code, start):
        seconds = time.perf_counter() - start
        route = self.path if self.path in ROUTES else "unmatched"
        REQUESTS.labels(method, route, str(code)).inc()
        DURATION.labels(method, route).observe(seconds)
        print(
            json.dumps({
                "level": "info",
                "msg": "request",
                "method": method,
                "route": route,
                "status": code,
                "duration_s": round(seconds, 4),
            }),
            flush=True,
        )

    def do_GET(self):
        start = time.perf_counter()
        if self.path == "/":
            code = 200
            self.send_json(code, {
                "message": "Notes API is running",
                "endpoints": ["/healthz", "/notes", "/metrics"],
            })
        elif self.path == "/healthz":
            code = 200
            self.send_json(code, {"status": "ok"})
        elif self.path == "/notes":
            code = 200
            self.send_json(code, {"notes": notes})
        elif self.path == "/metrics":
            code = 200
            self.send_raw(code, generate_latest(), CONTENT_TYPE_LATEST)
        else:
            code = 404
            self.send_json(code, {"error": "Not found"})
        self.record_metrics("GET", code, start)

    def do_POST(self):
        start = time.perf_counter()
        if self.path != "/notes":
            code = 404
            self.send_json(code, {"error": "Not found"})
            self.record_metrics("POST", code, start)
            return

        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length))

            if not isinstance(data, dict) or not isinstance(data.get("text"), str):
                code = 400
                self.send_json(code, {"error": "A text field is required"})
                self.record_metrics("POST", code, start)
                return

            note = {"id": len(notes) + 1, "text": data["text"]}
            notes.append(note)
            code = 201
            self.send_json(code, note)
            self.record_metrics("POST", code, start)

        except (ValueError, json.JSONDecodeError):
            code = 400
            self.send_json(code, {"error": "Invalid JSON"})
            self.record_metrics("POST", code, start)

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda signum, frame: sys.exit(0))
    port = int(os.environ.get("PORT", "8080"))
    server = HTTPServer(("0.0.0.0", port), NotesHandler)
    host, actual_port = server.server_address[:2]
    print(
        json.dumps({"level": "info", "msg": f"notes service listening on {host}:{actual_port}"}),
        flush=True,
    )
    server.serve_forever()
