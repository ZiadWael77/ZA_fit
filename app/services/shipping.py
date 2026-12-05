"""Egyptian governorates with flat shipping costs (EGP). Adjust to your courier's rates."""
from decimal import Decimal
from typing import Optional

GOVERNORATES: list[tuple[str, int]] = [
    ("القاهرة", 50), ("الجيزة", 50), ("الإسكندرية", 60),
    ("القليوبية", 60), ("الشرقية", 65), ("الدقهلية", 65), ("الغربية", 65), ("المنوفية", 65),
    ("البحيرة", 65), ("كفر الشيخ", 65), ("دمياط", 70), ("بورسعيد", 70), ("الإسماعيلية", 70), ("السويس", 70),
    ("الفيوم", 70), ("بني سويف", 75), ("المنيا", 80),
    ("أسيوط", 85), ("سوهاج", 90), ("قنا", 90), ("الأقصر", 95), ("أسوان", 100),
    ("البحر الأحمر", 110), ("الوادي الجديد", 120), ("مطروح", 120), ("شمال سيناء", 130), ("جنوب سيناء", 130),
]
_BY_NAME = dict(GOVERNORATES)


def shipping_cost_for(governorate: str) -> Optional[Decimal]:
    cost = _BY_NAME.get(governorate)
    return Decimal(cost).quantize(Decimal("0.01")) if cost is not None else None