"""Lightweight local JSON API for zero-flash polling and real Azure SQL health checks."""

from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse

from components.spatial_app import build_spatial_payload
from config import AppSettings
from data_layer import AzureSQLDataClient, MockDataEngine, fetch_dashboard_data

_LOCK = threading.Lock()
_SERVER_STARTED = False
_MOCK_ENGINE = MockDataEngine()
_SQL_CACHE: dict[str, Any] = {"ts": 0.0, "payload": None}


class _ReusableHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True


def _make_handler(settings: AppSettings):
    class LiveHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _send_json(self, code: int, obj: dict[str, Any]) -> None:
            body = json.dumps(obj).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_OPTIONS(self) -> None:  # noqa: N802
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
            self.end_headers()

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path == "/api/health":
                if not settings.has_sql_credentials:
                    self._send_json(
                        200,
                        {
                            "ok": False,
                            "sql": {"s": "bad", "v": "No creds", "sub": "Configure .streamlit/secrets.toml"},
                            "asa": {"s": "warn", "v": "Unknown", "sub": "SQL credentials missing"},
                            "eh": {"s": "warn", "v": "Unknown", "sub": "SQL credentials missing"},
                        },
                    )
                    return
                try:
                    res = AzureSQLDataClient(settings).check_health()
                    self._send_json(200, res)
                except Exception as exc:
                    self._send_json(
                        200,
                        {
                            "ok": False,
                            "sql": {"s": "bad", "v": "Unreachable", "sub": str(exc)[:90]},
                            "asa": {"s": "warn", "v": "Unknown", "sub": "SQL unreachable"},
                            "eh": {"s": "warn", "v": "Unknown", "sub": "SQL unreachable"},
                        },
                    )
                return

            if parsed.path == "/api/live":
                qs = parse_qs(parsed.query)
                mode = (qs.get("mode", ["sql"])[0] or "sql").lower()
                use_mock = mode != "sql"
                if not use_mock:
                    now = time.monotonic()
                    with _LOCK:
                        if _SQL_CACHE["payload"] is not None and (now - _SQL_CACHE["ts"]) < 8.0:
                            self._send_json(200, _SQL_CACHE["payload"])
                            return
                    bundle = fetch_dashboard_data(_MOCK_ENGINE, settings=settings, use_mock=False)
                    payload = build_spatial_payload(bundle, default_style="Daylight 3D")
                    payload["has_sql_credentials"] = settings.has_sql_credentials
                    payload["api_url"] = "http://127.0.0.1:8509"
                    with _LOCK:
                        _SQL_CACHE["ts"] = time.monotonic()
                        _SQL_CACHE["payload"] = payload
                    self._send_json(200, payload)
                    return

                with _LOCK:
                    bundle = fetch_dashboard_data(_MOCK_ENGINE, settings=settings, use_mock=True)
                payload = build_spatial_payload(bundle, default_style="Daylight 3D")
                payload["has_sql_credentials"] = settings.has_sql_credentials
                payload["api_url"] = "http://127.0.0.1:8509"
                self._send_json(200, payload)
                return

            self._send_json(404, {"error": "Not found"})

    return LiveHandler


def ensure_live_api(settings: AppSettings, port: int = 8509) -> str:
    """Start the local JSON API once per process and return its base URL."""
    global _SERVER_STARTED
    with _LOCK:
        if not _SERVER_STARTED:
            try:
                srv = _ReusableHTTPServer(("127.0.0.1", port), _make_handler(settings))
                t = threading.Thread(target=srv.serve_forever, daemon=True)
                t.start()
                _SERVER_STARTED = True
            except OSError:
                _SERVER_STARTED = True
    return f"http://127.0.0.1:{port}"
