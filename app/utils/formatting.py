"""Jinja filters and Arabic display labels."""
from datetime import timezone
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

CAIRO = ZoneInfo("Africa/Cairo")

STATUS_LABELS_AR = {
    "Pending": "قيد الانتظار",
    "Confirmed": "مؤكد",
    "Shipped": "تم الشحن",
    "Delivered": "تم التسليم",
    "Cancelled": "ملغي",
}
PAYMENT_LABELS_AR = {
    "COD": "الدفع عند الاستلام",
    "Vodafone Cash": "فودافون كاش",
    "InstaPay": "إنستاباي",
}


def egp(value) -> str:
    try:
        amount = Decimal(value or 0)
    except InvalidOperation:
        amount = Decimal(0)
    return f"{amount:,.2f} ج.م"


def local_dt(value) -> str:
    """Convert a UTC datetime (naive or aware) to Cairo time."""
    if value is None:
        return ""
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(CAIRO).strftime("%Y-%m-%d %H:%M")


def register_template_helpers(app) -> None:
    app.add_template_filter(egp, "egp")
    app.add_template_filter(local_dt, "local_dt")
    app.add_template_filter(lambda v: STATUS_LABELS_AR.get(v, v), "status_ar")
    app.add_template_filter(lambda v: PAYMENT_LABELS_AR.get(v, v), "payment_ar")