#!/usr/bin/env python3
"""Minimal membership/class target used by generated-API smoke (CI and local)."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HOST = "0.0.0.0"
PORT = 3000
SESSION_COOKIE = "smoke_session=ok"
VALID_EMAIL = "operator@pilot.local"
VALID_PASSWORD = "password123"

MEMBERS: dict[int, dict] = {}
CLASSES: dict[int, dict] = {}
NEXT_MEMBER_ID = 1
NEXT_CLASS_ID = 1


LOGIN_PAGE = """<!DOCTYPE html>
<html>
  <body>
    <h1>Sign in</h1>
    <form method="post" action="/session">
      <input id="email" name="email" type="text">
      <input id="password" name="password" type="password">
      <button type="submit">Sign in</button>
    </form>
  </body>
</html>
"""

DASHBOARD = """<!DOCTYPE html>
<html>
  <body>
    <h1>Dashboard</h1>
    <p>Signed in</p>
  </body>
</html>
"""


def _authorized(headers: dict[str, str]) -> bool:
    return SESSION_COOKIE.split("=", 1)[0] + "=" in headers.get("Cookie", "")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        print(f"[smoke-pilot] {self.address_string()} {format % args}")

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        query = parse_qs(parsed.query)

        if path == "/health":
            return self._json(200, {"status": "ok"})
        if path == "/session/new":
            return self._html(200, LOGIN_PAGE)
        if path == "/":
            return self._html(200, DASHBOARD)

        if not _authorized(self.headers):
            return self._json(401, {"error": "unauthorized"})

        if path == "/api/members":
            rows = list(MEMBERS.values())
            q = (query.get("q") or [""])[0].strip().lower()
            if q:
                rows = [row for row in rows if q in row.get("email", "").lower()]
            return self._json(200, {"members": rows})

        member_id = _id_from(path, "/api/members/")
        if member_id is not None:
            row = MEMBERS.get(member_id)
            if not row:
                return self._json(404, {"error": "not found"})
            return self._json(200, row)

        if path == "/api/class_sessions":
            return self._json(200, {"class_sessions": list(CLASSES.values())})

        class_id = _id_from(path, "/api/class_sessions/")
        if class_id is not None and "/cancel" not in path:
            row = CLASSES.get(class_id)
            if not row:
                return self._json(404, {"error": "not found"})
            return self._json(200, row)

        return self._json(404, {"error": "not found"})

    def do_POST(self):
        global NEXT_MEMBER_ID, NEXT_CLASS_ID
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        body = self._read_body()

        if path == "/session":
            form = parse_qs(body.decode("utf-8", errors="replace"))
            email = (form.get("email") or [""])[0]
            password = (form.get("password") or [""])[0]
            if email == VALID_EMAIL and password == VALID_PASSWORD:
                self.send_response(302)
                self.send_header("Location", "/")
                self.send_header("Set-Cookie", f"{SESSION_COOKIE}; Path=/")
                self.end_headers()
                return
            return self._html(401, LOGIN_PAGE)

        if not _authorized(self.headers):
            return self._json(401, {"error": "unauthorized"})

        payload = _json_body(body)

        if path == "/api/members":
            row = {
                "id": NEXT_MEMBER_ID,
                "first_name": payload.get("first_name"),
                "last_name": payload.get("last_name"),
                "email": payload.get("email"),
                "phone": payload.get("phone"),
                "status": payload.get("status", "active"),
            }
            MEMBERS[NEXT_MEMBER_ID] = row
            NEXT_MEMBER_ID += 1
            return self._json(201, row)

        if path == "/api/class_sessions":
            row = {
                "id": NEXT_CLASS_ID,
                "title": payload.get("title"),
                "description": payload.get("description"),
                "starts_at": payload.get("starts_at"),
                "ends_at": payload.get("ends_at"),
                "capacity": payload.get("capacity"),
                "status": "scheduled",
            }
            CLASSES[NEXT_CLASS_ID] = row
            NEXT_CLASS_ID += 1
            return self._json(201, row)

        return self._json(404, {"error": "not found"})

    def do_PATCH(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        if not _authorized(self.headers):
            return self._json(401, {"error": "unauthorized"})
        payload = _json_body(self._read_body())

        if path.endswith("/cancel"):
            class_id = _id_from(path[: -len("/cancel")], "/api/class_sessions/")
            row = CLASSES.get(class_id) if class_id is not None else None
            if not row:
                return self._json(404, {"error": "not found"})
            row["status"] = "cancelled"
            row["cancellation_reason"] = payload.get("cancellation_reason", "cancelled")
            return self._json(200, row)

        member_id = _id_from(path, "/api/members/")
        if member_id is not None:
            row = MEMBERS.get(member_id)
            if not row:
                return self._json(404, {"error": "not found"})
            row.update({key: value for key, value in payload.items() if value is not None})
            return self._json(200, row)

        class_id = _id_from(path, "/api/class_sessions/")
        if class_id is not None:
            row = CLASSES.get(class_id)
            if not row:
                return self._json(404, {"error": "not found"})
            row.update({key: value for key, value in payload.items() if value is not None})
            return self._json(200, row)

        return self._json(404, {"error": "not found"})

    def _read_body(self) -> bytes:
        length = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(length) if length else b""

    def _json(self, status: int, payload: dict):
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _html(self, status: int, body: str):
        raw = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


def _json_body(raw: bytes) -> dict:
    if not raw:
        return {}
    try:
        payload = json.loads(raw.decode("utf-8"))
    except json.JSONDecodeError:
        return {}
    return payload if isinstance(payload, dict) else {}


def _id_from(path: str, prefix: str) -> int | None:
    if not path.startswith(prefix):
        return None
    rest = path[len(prefix):].strip("/")
    if not rest or "/" in rest:
        return None
    try:
        return int(rest)
    except ValueError:
        return None


if __name__ == "__main__":
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
