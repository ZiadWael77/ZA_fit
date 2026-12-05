"""Cart helpers. The browser only stores (variant_id, quantity); everything else comes from here."""
from flask import current_app
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app.extensions import db
from app.models import ProductVariant

MAX_LINES = 50


def _as_int(value):
    if isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def normalize_items(raw) -> dict[int, int]:
    """[{'variant_id': 1, 'quantity': 2}, ...] -> {variant_id: quantity}; duplicates are summed, junk is dropped."""
    items: dict[int, int] = {}
    if not isinstance(raw, list):
        return items
    for entry in raw[:MAX_LINES]:
        if not isinstance(entry, dict):
            continue
        variant_id, qty = _as_int(entry.get("variant_id")), _as_int(entry.get("quantity"))
        if variant_id is None or qty is None or variant_id <= 0 or qty <= 0:
            continue
        items[variant_id] = min(items.get(variant_id, 0) + qty, 10_000)
    return items


def validate_cart(items: dict[int, int]) -> dict:
    """Read-only check of a cart against live data (price, stock, availability)."""
    max_qty = current_app.config["CART_MAX_QTY_PER_ITEM"]
    variants = {}
    if items:
        rows = db.session.scalars(
            select(ProductVariant)
            .where(ProductVariant.id.in_(list(items)))
            .options(joinedload(ProductVariant.product))
        ).all()
        variants = {v.id: v for v in rows}

    lines, subtotal = [], 0
    for variant_id, requested in items.items():
        v = variants.get(variant_id)
        if v is None or not v.product.is_active:
            lines.append({
                "variant_id": variant_id, "quantity": 0, "status": "unavailable",
                "message": "تمت إزالة منتج من السلة لأنه لم يعد متاحاً.",
            })
            continue

        price = v.product.base_price
        label = f"{v.product.name_ar} ({v.color_name_ar} / {v.size})"
        limit = min(v.stock_quantity, max_qty)
        quantity = min(requested, limit)

        if v.stock_quantity <= 0:
            status, message = "out_of_stock", f"نفدت كمية «{label}» وتمت إزالته من السلة."
        elif quantity < requested:
            status, message = "reduced", f"تم تعديل كمية «{label}» إلى {quantity} حسب المتاح."
        else:
            status, message = "ok", ""

        line_total = price * quantity
        subtotal += line_total
        lines.append({
            "variant_id": v.id,
            "product_id": v.product_id,
            "product_name": v.product.name_ar,
            "color_name": v.color_name_ar,
            "color_hex": v.color_hex,
            "size": v.size,
            "image_url": v.image_url,
            "unit_price": str(price),
            "quantity": quantity,
            "stock": v.stock_quantity,
            "max_qty": limit,
            "line_total": str(line_total),
            "status": status,
            "message": message,
        })

    return {"items": lines, "subtotal": str(subtotal if subtotal else "0.00")}