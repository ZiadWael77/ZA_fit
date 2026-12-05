"""Order business logic. Cancelling an order returns its quantities to stock."""
from collections import defaultdict

from sqlalchemy import select

from app.extensions import db
from app.models import Order, OrderStatus, ProductVariant


def change_order_status(order_id: int, new_status: OrderStatus) -> tuple[bool, str]:
    """Change an order's status inside one transaction.

    - * -> Cancelled : stock is restored to every ordered variant.
    - Cancelled -> * : stock is deducted again (refused if stock is insufficient).
    Rows are locked (SELECT ... FOR UPDATE) so a double-click can never restore stock twice.
    """
    order = db.session.execute(
        select(Order).where(Order.id == order_id).with_for_update()
    ).scalar_one_or_none()
    if order is None:
        return False, "الطلب غير موجود."

    old_status = order.status
    if old_status == new_status:
        return True, "لم تتغير حالة الطلب."

    touches_stock = new_status == OrderStatus.CANCELLED or old_status == OrderStatus.CANCELLED
    if touches_stock and order.items:
        needed = defaultdict(int)
        for item in order.items:
            needed[item.variant_id] += item.quantity

        variants = {
            v.id: v
            for v in db.session.execute(
                select(ProductVariant)
                .where(ProductVariant.id.in_(list(needed)))
                .order_by(ProductVariant.id)  # consistent lock order avoids deadlocks
                .with_for_update()
            ).scalars()
        }

        if new_status == OrderStatus.CANCELLED:
            for variant_id, qty in needed.items():
                variants[variant_id].stock_quantity += qty
        else:  # re-activating a cancelled order
            short = [v for vid, v in variants.items() if v.stock_quantity < needed[vid]]
            if short:
                db.session.rollback()
                names = "، ".join(f"{v.color_name_ar}/{v.size}" for v in short)
                return False, f"لا يمكن إعادة تفعيل الطلب: المخزون غير كافٍ للمتغيرات ({names})."
            for variant_id, qty in needed.items():
                variants[variant_id].stock_quantity -= qty

    order.status = new_status
    db.session.commit()

    if new_status == OrderStatus.CANCELLED and touches_stock:
        return True, "تم إلغاء الطلب وإعادة الكميات إلى المخزون."
    return True, "تم تحديث حالة الطلب."