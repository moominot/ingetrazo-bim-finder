# SPDX-License-Identifier: GPL-3.0-or-later
"""Signing in to BIMobject: OAuth 2.0 «authorization code» with PKCE (RFC 7636), in the user's own browser. The password is
only ever typed at BIMobject's page; the answer comes back to a small server on this computer that lives as long as the wait.
There is no client secret, and the token is kept in memory only: closing IngeTrazo forgets it.

Pure Python (no Qt). ``Session.sign_in`` blocks: call it from a worker."""
from __future__ import annotations

import base64
import hashlib
import hmac
import html
import secrets
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer

AUTHORIZE = "https://auth.bim.com/connect/authorize"
TOKEN = "https://auth.bim.com/connect/token"
ISSUER = "https://auth.bim.com"
SCOPES = "search_api search_api_downloadbinary"
PORT = 47821
#: To be written, letter by letter, in the application's form at developer.bimobject.com.
REDIRECT = f"http://localhost:{PORT}/callback"
WAIT = 300


class SignInError(Exception):
    """``kind``: "cancelled", "timeout", "refused" (BIMobject said no), "port" (another program has the port)."""

    def __init__(self, kind: str, detail: str = ""):
        super().__init__(detail or kind)
        self.kind = kind


def challenge(verifier: str) -> str:
    return base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest()).rstrip(b"=").decode("ascii")


def authorize_url(client_id: str, state: str, verifier: str) -> str:
    return AUTHORIZE + "?" + urllib.parse.urlencode({
        "response_type": "code", "client_id": client_id, "redirect_uri": REDIRECT, "scope": SCOPES, "state": state,
        "code_challenge": challenge(verifier), "code_challenge_method": "S256"})


class _Server(HTTPServer):
    allow_reuse_address = False                     # (on Windows it would let two programs share the port)


def wait_for_code(state: str, opened, done_text: str, cancelled: threading.Event, seconds: float = WAIT,
                  port: int = PORT) -> str:
    """Listens, calls ``opened()`` (which opens the browser) and returns the code that comes back with our ``state``."""
    answer: dict[str, str] = {}

    class Handler(BaseHTTPRequestHandler):
        timeout = 5                                 # a connection that says nothing does not hold the rest

        def do_GET(self):                           # noqa: N802 (http.server)
            parts = urllib.parse.urlsplit(self.path)
            query = {k: v[0] for k, v in urllib.parse.parse_qs(parts.query).items()}
            good = (parts.path == "/callback" and hmac.compare_digest(query.get("state", "").encode(), state.encode())
                    and query.get("iss", ISSUER).rstrip("/") == ISSUER and ("code" in query or "error" in query))
            if good:
                answer.update(query)
            body = f"<!doctype html><meta charset=utf-8><p>{html.escape(done_text)}</p>".encode() if good else b""
            self.send_response(200 if good else 404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_args):              # the address has the code in it: never written down
            pass

    try:
        server = _Server(("127.0.0.1", port), Handler)
    except OSError as exc:
        raise SignInError("port", str(exc)) from exc
    with server:
        server.timeout = 0.25
        opened()
        end = time.monotonic() + seconds
        while not answer:
            if cancelled.is_set():
                raise SignInError("cancelled")
            if time.monotonic() > end:
                raise SignInError("timeout")
            server.handle_request()
    if "code" not in answer:
        raise SignInError("refused", answer.get("error", ""))
    return answer["code"]


class Session:
    """The token of one client id. ``post(url, fields) -> dict`` and ``browse(url)`` are handed in (and faked in tests)."""

    def __init__(self, client_id: str, post, browse, done_text: str = "OK"):
        self.client_id, self._post, self._browse, self._done = client_id, post, browse, done_text
        self._token, self._until = "", 0.0
        self.cancelled = threading.Event()

    def signed_in(self) -> bool:
        return bool(self._token) and time.monotonic() < self._until

    def token(self) -> str:
        return self._token if self.signed_in() else ""

    def forget(self) -> None:
        self._token, self._until = "", 0.0

    def sign_in(self, seconds: float = WAIT) -> None:
        self.cancelled.clear()
        state, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(64)
        code = wait_for_code(state, lambda: self._browse(authorize_url(self.client_id, state, verifier)), self._done,
                             self.cancelled, seconds)
        got = self._post(TOKEN, {"grant_type": "authorization_code", "code": code, "redirect_uri": REDIRECT,
                                 "client_id": self.client_id, "code_verifier": verifier})
        token = got.get("access_token")
        if not isinstance(token, str) or not token:
            raise SignInError("refused", str(got.get("error") or "no token"))
        try:
            lasts = float(got.get("expires_in") or 3600)
        except (TypeError, ValueError):
            lasts = 3600.0
        self._token, self._until = token, time.monotonic() + max(lasts - 60, 30)
