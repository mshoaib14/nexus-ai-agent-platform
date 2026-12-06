"""A development stand-in for a team chat webhook.

It accepts JSON POSTs (the Slack-style {"text": ...} payload Nexus sends), keeps the
latest ones in memory and shows them at / (HTML) and /messages (JSON). Use it for local
demos and end-to-end tests; it is not meant for production.
"""

import html
import json
import os
import threading
from collections import deque
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

MAX_MESSAGES = 200
MAX_BODY_BYTES = 64 * 1024

messages: deque[dict[str, Any]] = deque(maxlen=MAX_MESSAGES)
lock = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", 0))
        if length > MAX_BODY_BYTES:
            self._send(413, {"error": "payload too large"})
            return
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            self._send(400, {"error": "invalid JSON"})
            return
        entry = {"received_at": datetime.now(UTC).isoformat(), "path": self.path, "payload": payload}
        with lock:
            messages.appendleft(entry)
        self._send(200, {"ok": True})

    def do_GET(self) -> None:
        with lock:
            snapshot = list(messages)
        if self.path == "/messages":
            self._send(200, snapshot)
        elif self.path == "/health":
            self._send(200, {"status": "ok"})
        elif self.path == "/":
            self._send_html(snapshot)
        else:
            self._send(404, {"error": "not found"})

    def do_DELETE(self) -> None:
        if self.path != "/messages":
            self._send(404, {"error": "not found"})
            return
        with lock:
            messages.clear()
        self._send(200, {"ok": True})

    def _send(self, status: int, body: Any) -> None:
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _send_html(self, snapshot: list[dict[str, Any]]) -> None:
        rows = "".join(
            f"<li><time>{html.escape(m['received_at'])}</time>"
            f"<p>{html.escape(str(m['payload'].get('text', m['payload'])))}</p></li>"
            for m in snapshot
        )
        page = (
            "<!doctype html><meta charset=utf-8><title>Team channel (dev)</title>"
            "<style>body{font:14px system-ui;max-width:720px;margin:2rem auto;color:#141a24}"
            "li{border:1px solid #e3e6eb;border-radius:8px;padding:.75rem;margin:.5rem 0;list-style:none}"
            "time{color:#7a8494;font-size:12px}</style>"
            "<h1>Team channel (development webhook sink)</h1>"
            f"<ul>{rows or '<p>No messages yet.</p>'}</ul>"
        ).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(page)))
        self.end_headers()
        self.wfile.write(page)

    def log_message(self, format: str, *args: Any) -> None:
        return


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()  # noqa: S104 - container service
