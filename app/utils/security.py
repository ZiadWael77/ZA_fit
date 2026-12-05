"""CSRF protection, safe redirect validation and a small login throttle."""
import hmac
import secrets
import time

from flask import abort, request, session


def get_csrf_token() -> str:
    token = session.get("_csrf")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf"] = token
    return token


def protect_csrf() -> None:
    """before_request hook: every state-changing request must carry the session token."""
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        sent = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token", "")
        expected = session.get("_csrf", "")
        if not expected or not hmac.compare_digest(sent.encode(), expected.encode()):
            abort(400)


def is_safe_next(target: str) -> bool:
    """Only allow redirects to local admin URLs (prevents open redirects)."""
    return bool(target) and target.startswith("/admin/") and not target.startswith("//") and "\\" not in target


class LoginThrottle:
    """In-memory brute-force limiter (per process). Use Redis or a reverse proxy for multi-worker setups."""

    def __init__(self, max_attempts: int = 5, window_seconds: int = 600):
        self.max_attempts = max_attempts
        self.window = window_seconds
        self._failures: dict[str, list[float]] = {}

    def _recent(self, key: str) -> list[float]:
        cutoff = time.time() - self.window
        recent = [t for t in self._failures.get(key, []) if t > cutoff]
        self._failures[key] = recent
        return recent

    def is_blocked(self, key: str) -> bool:
        return len(self._recent(key)) >= self.max_attempts

    def register_failure(self, key: str) -> None:
        self._recent(key).append(time.time())

    def reset(self, key: str) -> None:
        self._failures.pop(key, None)