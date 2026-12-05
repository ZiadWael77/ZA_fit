"""Checkout: form validation and atomic order placement."""
import re
from decimal import Decimal

from flask import current_app
from sqlalchemy import select
from sqlalchemy.exc import OperationalError

from app.extensions import db
from app.models import Order, OrderItem, OrderStatus, PaymentMethod, Product, ProductVariant
from app.services.shipping import shipping_cost_for

_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "0123456789" * 2)
_PHONE_RE = re.compile(r"^01[0125]\d{8}$")


class CheckoutError(Exception):
    def __init__(self, messages: list[str]):
        super().__init__("; ".join(messages))
        self.messages = messages


def normalize_phone(raw: str) -> str:
    digits = re.sub(r"[\s\-()]", "", raw.translate(_ARABIC_DIGITS))
    if digits.startswith("+20"):
        digits = "0" + digits[3:]
    elif digits.startswith("0020"):
        digits = "0" + digits[4:]
    elif digits.startswith("20") and len(digits) == 12:
        digits = "0" + digits[2:]
    return digits


def validate_customer(form) -> tuple[dict, list[str]]:
    clean = {
        "customer_name": form.get("customer_name", "").strip(),
        "customer_phone": normalize_phone(form.get("customer_phone", "").strip()),
        "governorate": form.get("governorate", "").strip(),
        "address": form.get("address", "").strip(),
        "notes": form.get("notes", "").strip(),
        "payment_method": form.get("payment_method", PaymentMethod.COD.value).strip(),
    }
    errors = []
    if not 2 <= len(clean["customer_name"]) <= 120:
        errors.append("يرجى إدخال الاسم الكامل.")
    if not _PHONE_RE.match(clean["customer_phone"]):
        errors.append("رقم الهاتف غير صحيح. مثال: 01012345678")
    if shipping_cost_for(clean["governorate"]) is None:
        errors.append("يرجى اختيار المحافظة.")
    if not 10 <= len(clean["address"]) <= 500:
        errors.append("يرجى كتابة العنوان بالتفصيل (الشارع، رقم المبنى، المنطقة).")
    if len(clean["notes"]) > 500:
        errors.append("الملاحظات طويلة جداً (الحد الأقصى 500 حرف).")
    try:
        PaymentMethod(clean["payment_method"])
    except ValueError:
        errors.append("يرجى اختيار طريقة دفع صحيحة.")
    return clean, errors


def place_order(customer: dict, items: dict[int, int]) -> Order:
    """Create an order atomically. Retries once if MySQL reports a deadlock/lock timeout."""
    for attempt in (1, 2):
        try:
            return _place_order_once(customer, items)
        except OperationalError:
            db.session.rollback()
            if attempt == 2:
                raise


def _place_order_once(customer: dict, items: dict[int, int]) -> Order:
    max_qty = current_app.config["CART_MAX_QTY_PER_ITEM"]

    # 1) Lock every variant row (stable id order avoids deadlocks between concurrent checkouts).
    variants = {
        v.id: v
        for v in db.session.scalars(
            select(ProductVariant)
            .where(ProductVariant.id.in_(list(items)))
            .order_by(ProductVariant.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        ).all()
    }
    products = {
        p.id: p
        for p in db.session.scalars(
            select(Product).where(Product.id.in_({v.product_id for v in variants.values()}))
        ).all()
    }

    # 2) Verify availability under the lock.
    errors = []
    for variant_id, qty in items.items():
        variant = variants.get(variant_id)
        product = products.get(variant.product_id) if variant else None
        if variant is None or product is None or not product.is_active:
            errors.append("أحد المنتجات في سلتك لم يعد متاحاً.")
            continue
        label = f"{product.name_ar} ({variant.color_name_ar} / {variant.size})"
        if qty > max_qty:
            errors.append(f"الحد الأقصى للكمية من «{label}» هو {max_qty}.")
        elif variant.stock_quantity <= 0:
            errors.append(f"نفدت كمية «{label}».")
        elif variant.stock_quantity < qty:
            errors.append(f"الكمية المتاحة من «{label}» هي {variant.stock_quantity} فقط.")
    if errors:
        db.session.rollback()
        raise CheckoutError(errors)

    # 3) Deduct stock, snapshot prices, create the order.
    shipping = shipping_cost_for(customer["governorate"])
    order = Order(
        customer_name=customer["customer_name"],
        customer_phone=customer["customer_phone"],
        governorate=customer["governorate"],
        address=customer["address"],
        notes=customer["notes"] or None,
        payment_method=PaymentMethod(customer["payment_method"]),
        status=OrderStatus.PENDING,
        shipping_cost=shipping,
        total_amount=Decimal("0.00"),
    )
    subtotal = Decimal("0.00")
    for variant_id, qty in items.items():
        variant = variants[variant_id]
        price = products[variant.product_id].base_price
        variant.stock_quantity -= qty
        order.items.append(OrderItem(variant_id=variant_id, quantity=qty, unit_price=price))
        subtotal += price * qty
    order.total_amount = subtotal + shipping

    try:
        db.session.add(order)
        db.session.commit()  # releases the row locks
    except Exception:
        db.session.rollback()
        raise
    return order