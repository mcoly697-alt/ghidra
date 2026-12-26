"""Standard-library HTTP API and browser interface."""

from __future__ import annotations

import hmac
import json
import logging
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Type

from kallamoulah_ai.config import Settings
from kallamoulah_ai.errors import AssistantError
from kallamoulah_ai.orchestrator import Assistant

LOGGER = logging.getLogger("kallamoulah.server")
MAX_REQUEST_BYTES = 16_384
SESSION_ID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
    r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
WEB_INDEX = PROJECT_ROOT / "web" / "index.html"
OPENAPI_DOCUMENT = PROJECT_ROOT / "docs" / "openapi.json"


def create_handler(
    settings: Settings, assistant: Assistant
) -> Type[BaseHTTPRequestHandler]:
    class RequestHandler(BaseHTTPRequestHandler):
        server_version = "KallamoulahAI/0.1"
        sys_version = ""

        def do_GET(self) -> None:
            if self.path == "/healthz":
                self._json_response(
                    200,
                    {
                        "status": "ok",
                        "model_provider_configured": assistant.provider is not None,
                        "local_inference": False,
                    },
                )
                return
            if self.path == "/v1/openapi.json":
                try:
                    document = OPENAPI_DOCUMENT.read_bytes()
                except OSError:
                    self._json_response(500, {"error": "API documentation unavailable"})
                    return
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(document)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(document)
                return
            if self.path == "/":
                try:
                    page = WEB_INDEX.read_bytes()
                except OSError:
                    self._json_response(500, {"error": "Web interface unavailable"})
                    return
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(page)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header(
                    "Content-Security-Policy",
                    "default-src 'self'; style-src 'unsafe-inline'; "
                    "script-src 'unsafe-inline'; connect-src 'self'; "
                    "base-uri 'none'; frame-ancestors 'none'",
                )
                self.end_headers()
                self.wfile.write(page)
                return
            self._json_response(404, {"error": "Not found"})

        def do_POST(self) -> None:
            if self.path != "/v1/chat":
                self._json_response(404, {"error": "Not found"})
                return
            if not self._authorized():
                self._json_response(
                    401,
                    {"error": "Unauthorized"},
                    {"WWW-Authenticate": "Bearer"},
                )
                return
            if self.headers.get("Transfer-Encoding"):
                self._json_response(400, {"error": "Transfer-Encoding is not supported"})
                return
            try:
                content_length = int(self.headers.get("Content-Length", ""))
            except ValueError:
                self._json_response(400, {"error": "Invalid Content-Length"})
                return
            if content_length < 0:
                self._json_response(400, {"error": "Invalid Content-Length"})
                return
            if content_length > MAX_REQUEST_BYTES:
                self._json_response(413, {"error": "Request body is too large"})
                return
            try:
                request = json.loads(self.rfile.read(content_length))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._json_response(400, {"error": "Request body must be valid JSON"})
                return
            if not isinstance(request, dict) or set(request) - {
                "message",
                "conversation_id",
            }:
                self._json_response(400, {"error": "Invalid request fields"})
                return
            message = request.get("message")
            if not isinstance(message, str):
                self._json_response(400, {"error": "message must be a string"})
                return
            conversation_id = request.get("conversation_id")
            if conversation_id is not None and (
                not isinstance(conversation_id, str)
                or not SESSION_ID_RE.fullmatch(conversation_id)
            ):
                self._json_response(400, {"error": "conversation_id must be a UUID"})
                return
            try:
                self._json_response(
                    200, assistant.chat(message, conversation_id)
                )
            except AssistantError as error:
                self._json_response(error.status_code, {"error": error.message})
            except Exception as error:
                LOGGER.error(
                    "Unhandled assistant request failure (%s)",
                    type(error).__name__,
                )
                self._json_response(500, {"error": "Internal server error"})

        def _authorized(self) -> bool:
            if not settings.api_token:
                return True
            provided = self.headers.get("Authorization", "")
            expected = f"Bearer {settings.api_token}"
            return hmac.compare_digest(provided, expected)

        def _json_response(
            self,
            status: int,
            payload: object,
            extra_headers: dict[str, str] | None = None,
        ) -> None:
            encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(encoded)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            for name, value in (extra_headers or {}).items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(encoded)

        def log_message(self, format: str, *args: object) -> None:
            LOGGER.info("HTTP request completed")

    return RequestHandler


def create_server(settings: Settings, assistant: Assistant) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(
        (settings.host, settings.port), create_handler(settings, assistant)
    )
