"""JSON endpoints for the AI features. CSRF token goes in the X-CSRF-Token header."""
from flask import current_app, jsonify, request

from app.blueprints.store import bp
from app.services import ai_service
from app.utils.security import LoginThrottle

# LoginThrottle is reused as a generic per-IP request counter (in-memory, per process).
_limiter = LoginThrottle(max_attempts=30, window_seconds=600)


def _error(message: str, status: int):
    return jsonify(ok=False, error=message), status


def _rate_limited() -> bool:
    _limiter.max_attempts = current_app.config["AI_RATE_LIMIT_REQUESTS"]
    client = request.remote_addr or "unknown"
    if _limiter.is_blocked(client):
        return True
    _limiter.register_failure(client)  # counts the request
    return False


@bp.post("/api/ai/compare")
def api_ai_compare():
    if _rate_limited():
        return _error("طلبات كثيرة خلال وقت قصير. حاول مرة أخرى بعد قليل.", 429)
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return _error("طلب غير صالح.", 400)

    ids = []
    raw_ids = payload.get("product_ids")
    for value in raw_ids[:5] if isinstance(raw_ids, list) else []:
        if isinstance(value, int) and not isinstance(value, bool) and value > 0 and value not in ids:
            ids.append(value)
    if not 2 <= len(ids) <= 3:
        return _error("اختر من منتجين إلى ثلاثة منتجات للمقارنة.", 400)

    goal = ai_service.clean_text(payload.get("goal"), 200)
    level = ai_service.normalize_level(payload.get("level"))
    try:
        return jsonify(ai_service.compare_products(ids, goal, level))
    except ai_service.CatalogError as exc:
        return _error(str(exc), 404)


@bp.post("/api/ai/assistant")
def api_ai_assistant():
    if _rate_limited():
        return _error("طلبات كثيرة خلال وقت قصير. حاول مرة أخرى بعد قليل.", 429)
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return _error("طلب غير صالح.", 400)

    message = ai_service.clean_text(payload.get("message"), current_app.config["AI_MAX_MESSAGE_CHARS"])
    if not message:
        return _error("اكتب سؤالك أولاً.", 400)
    history = ai_service.sanitize_history(payload.get("history"))
    return jsonify(ai_service.assistant_reply(message, history))