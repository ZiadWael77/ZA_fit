"""Admin: order management."""
from flask import abort, current_app, flash, redirect, render_template, request, url_for
from sqlalchemy import func, or_, select
from sqlalchemy.orm import selectinload

from app.blueprints.admin import bp
from app.extensions import db
from app.models import Order, OrderItem, OrderStatus, ProductVariant
from app.services.orders import change_order_status
from app.utils.security import is_safe_next

STATUS_VALUES = [s.value for s in OrderStatus]


@bp.get("/orders")
def orders():
    status = request.args.get("status", "")
    if status not in STATUS_VALUES:
        status = ""
    q = request.args.get("q", "").strip()

    stmt = select(Order).order_by(Order.id.desc())
    if status:
        stmt = stmt.where(Order.status == OrderStatus(status))
    if q:
        conditions = [
            Order.customer_name.contains(q, autoescape=True),
            Order.customer_phone.contains(q, autoescape=True),
        ]
        if q.isdigit() and len(q) < 10:
            conditions.append(Order.id == int(q))
        stmt = stmt.where(or_(*conditions))

    page = db.paginate(
        stmt,
        page=request.args.get("page", 1, type=int),
        per_page=current_app.config["ADMIN_PER_PAGE"],
        error_out=False,
    )
    rows = db.session.execute(select(Order.status, func.count(Order.id)).group_by(Order.status)).all()
    counts = {s.value: n for s, n in rows}
    args = {k: v for k, v in (("status", status), ("q", q)) if v}

    return render_template(
        "admin/orders_list.html",
        page=page, status=status, q=q, counts=counts, total_count=sum(counts.values()), args=args,
    )


@bp.get("/orders/<int:order_id>")
def order_detail(order_id):
    order = db.session.scalars(
        select(Order)
        .where(Order.id == order_id)
        .options(
            selectinload(Order.items)
            .joinedload(OrderItem.variant)
            .joinedload(ProductVariant.product)
        )
    ).first()
    if order is None:
        abort(404)
    return render_template("admin/order_detail.html", order=order)


@bp.post("/orders/<int:order_id>/status")
def order_update_status(order_id):
    next_url = request.form.get("next", "")
    if not is_safe_next(next_url):
        next_url = url_for("admin.order_detail", order_id=order_id)

    try:
        new_status = OrderStatus(request.form.get("status", ""))
    except ValueError:
        flash("حالة الطلب غير صالحة.", "error")
        return redirect(next_url)

    ok, message = change_order_status(order_id, new_status)
    flash(message, "success" if ok else "error")
    return redirect(next_url)