import json
import logging
import time
import traceback
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from uuid import uuid4

from prometheus_client import (
    CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest,
)

REQUESTS = Counter(
    "http_requests_total", "Completed application requests", ["method", "route", "status_code"]
)
DURATION = Histogram(
    "http_request_duration_seconds", "Application request duration in seconds",
    ["method", "route"], buckets=(0.005, 0.01, 0.05, 0.1, 0.25, 0.5, 0.75, 1, 2, 5),
)
ACTIVE = Gauge("http_active_requests", "Application requests in progress")
ROUTES = {"/api/fast", "/api/slow", "/api/error"}
# Seed each route so rate() can see the first increment after an initial scrape.
for route in ROUTES | {"unmatched"}:
    for status in (200, 404, 500):
        REQUESTS.labels("GET", route, str(status))

logging.basicConfig(level=logging.INFO, format="%(message)s")
LOGGER = logging.getLogger("telemetry")
logging.addLevelName(logging.WARNING, "WARN")


def log(level, **fields):
    LOGGER.log(level, json.dumps({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "level": logging.getLevelName(level),
        **fields,
    }))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def respond(self, status, body, content_type, correlation_id=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        if correlation_id:
            self.send_header("X-Request-ID", correlation_id)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/metrics":
            self.respond(200, generate_latest(), CONTENT_TYPE_LATEST)
            return

        route = path if path in ROUTES else "unmatched"
        correlation_id = str(uuid4())
        started = time.monotonic()
        stack_trace = None
        with ACTIVE.track_inprogress():
            try:
                status, message = 200, "OK"
                if route == "/api/slow":
                    time.sleep(0.8)
                elif route == "/api/error":
                    raise RuntimeError("Synthetic failure for the alert demonstration")
                elif route == "unmatched":
                    status, message = 404, "Route not found"
            except Exception:
                status, message = 500, "Internal server error"
                stack_trace = traceback.format_exc()

            body = json.dumps({"message": message, "correlationId": correlation_id}).encode()
            try:
                self.respond(status, body, "application/json", correlation_id)
            finally:
                REQUESTS.labels("GET", route, str(status)).inc()
                elapsed = time.monotonic() - started
                DURATION.labels("GET", route).observe(elapsed)
                level = {500: logging.ERROR, 404: logging.WARNING}.get(status, logging.INFO)
                log(level, event="http_request", method="GET", path=path, route=route,
                    status_code=status, correlationId=correlation_id,
                    duration_ms=round(elapsed * 1000, 2),
                    **({"stack_trace": stack_trace} if stack_trace else {}))

    def do_POST(self):
        if self.path != "/internal/alerts":
            self.respond(404, b"{}", "application/json")
            return
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 65536:
                raise ValueError("Invalid body size")
            payload = json.loads(self.rfile.read(size))
            if not isinstance(payload, dict) or not isinstance(payload.get("alerts"), list):
                raise ValueError("Invalid alert payload")
        except ValueError:
            self.respond(400, b"{}", "application/json")
            return
        log(logging.INFO, event="alert_notification", status=payload.get("status"),
            alerts=payload["alerts"])
        self.respond(200, b"{}", "application/json")


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
