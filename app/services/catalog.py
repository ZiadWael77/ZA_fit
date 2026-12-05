"""Helpers that turn Product / ProductVariant rows into storefront-friendly dicts."""


def color_options(variants) -> list[dict]:
    """Distinct (name, hex) colors, preserving order."""
    seen: dict[tuple, dict] = {}
    for v in variants:
        seen.setdefault((v.color_name_ar, v.color_hex.lower()), {"name": v.color_name_ar, "hex": v.color_hex})
    return list(seen.values())


def card_data(product) -> dict:
    variants = list(product.variants)
    available = [v for v in variants if v.stock_quantity > 0]
    image = next((v.image_url for v in available if v.image_url), None) or next(
        (v.image_url for v in variants if v.image_url), None
    )
    return {
        "id": product.id,
        "name": product.name_ar,
        "price": product.base_price,
        "image": image,
        "colors": color_options(available),  # only colors that can actually be bought
        "in_stock": bool(available),
    }


def variants_payload(product) -> list[dict]:
    """JSON payload for the product page variant selector."""
    return [
        {
            "id": v.id,
            "color_name": v.color_name_ar,
            "color_hex": v.color_hex,
            "size": v.size,
            "stock": v.stock_quantity,
            "image_url": v.image_url,
        }
        for v in product.variants
    ]