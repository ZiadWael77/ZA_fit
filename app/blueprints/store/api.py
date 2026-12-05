from flask import jsonify, request

from app.blueprints.store import bp
from app.services.cart import normalize_items, validate_cart


@bp.post("/api/cart/validate")
def api_cart_validate():
    """Body: {"items": [{"variant_id": 1, "quantity": 2}, ...]}. CSRF token goes in the X-CSRF-Token header."""
    payload = request.get_json(silent=True) or {}
    return jsonify(validate_cart(normalize_items(payload.get("items"))))