from flask import Blueprint, current_app
from sqlalchemy import select

from app.extensions import db
from app.models import Category

bp = Blueprint("store", __name__)


@bp.context_processor
def inject_store_context():
    return {
        "nav_categories": db.session.scalars(select(Category).order_by(Category.id)).all(),
        "max_qty": current_app.config["CART_MAX_QTY_PER_ITEM"],
        "payment_info": {
            "vodafone": current_app.config["VODAFONE_CASH_NUMBER"],
            "instapay": current_app.config["INSTAPAY_ADDRESS"],
        },
    }


from app.blueprints.store import ai_api, api, routes  # noqa: E402,F401