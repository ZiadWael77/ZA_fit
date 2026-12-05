from flask import Blueprint, g, redirect, request, session, url_for

from app.extensions import db
from app.models import Admin
from app.utils.security import is_safe_next

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.before_request
def load_admin_and_require_login():
    """Every /admin route requires a logged-in admin except the login page itself."""
    g.admin = None
    admin_id = session.get("admin_id")
    if admin_id:
        g.admin = db.session.get(Admin, admin_id)
        if g.admin is None:
            session.pop("admin_id", None)

    if g.admin is None and request.endpoint != "admin.login":
        target = request.full_path.rstrip("?") if request.method == "GET" else ""
        if is_safe_next(target):
            return redirect(url_for("admin.login", next=target))
        return redirect(url_for("admin.login"))


# Import route modules last (they import `bp` from this package).
from app.blueprints.admin import auth, dashboard, orders, products  # noqa: E402,F401