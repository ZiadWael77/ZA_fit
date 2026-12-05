from flask import current_app, render_template
from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from app.blueprints.admin import bp
from app.extensions import db
from app.models import Order, OrderStatus, Product, ProductVariant


@bp.get("/")
@bp.get("/dashboard")
def dashboard():
    threshold = current_app.config["LOW_STOCK_THRESHOLD"]
    scalar = db.session.scalar

    low_stock_filter = (Product.is_active.is_(True), ProductVariant.stock_quantity <= threshold)

    stats = {
        "total_orders": scalar(select(func.count(Order.id))) or 0,
        "pending_orders": scalar(
            select(func.count(Order.id)).where(Order.status == OrderStatus.PENDING)
        ) or 0,
        # Revenue = every order that is not cancelled.
        "revenue": scalar(
            select(func.coalesce(func.sum(Order.total_amount), 0)).where(
                Order.status != OrderStatus.CANCELLED
            )
        ),
        "low_stock_count": scalar(
            select(func.count(ProductVariant.id))
            .join(Product, ProductVariant.product_id == Product.id)
            .where(*low_stock_filter)
        ) or 0,
    }

    low_stock_items = db.session.scalars(
        select(ProductVariant)
        .join(Product, ProductVariant.product_id == Product.id)
        .where(*low_stock_filter)
        .options(joinedload(ProductVariant.product))
        .order_by(ProductVariant.stock_quantity, ProductVariant.id)
        .limit(10)
    ).all()

    recent_orders = db.session.scalars(select(Order).order_by(Order.id.desc()).limit(5)).all()

    return render_template(
        "admin/dashboard.html",
        stats=stats,
        low_stock_items=low_stock_items,
        recent_orders=recent_orders,
        threshold=threshold,
    )