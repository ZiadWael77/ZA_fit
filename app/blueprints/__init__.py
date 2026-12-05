"""Flask application factory."""
import os

from flask import Flask, redirect, render_template, request, url_for
from werkzeug.exceptions import HTTPException

from app.extensions import db
from app.utils.formatting import register_template_helpers
from app.utils.security import get_csrf_token, protect_csrf
from config import DEV_SECRET_KEY, get_config

ERROR_TEXTS = {
    400: ("طلب غير صالح", "تعذر معالجة الطلب. أعد تحميل الصفحة وحاول مرة أخرى."),
    403: ("غير مسموح", "ليس لديك صلاحية للوصول إلى هذه الصفحة."),
    404: ("الصفحة غير موجودة", "الرابط الذي طلبته غير موجود أو تم نقله."),
    405: ("طريقة الطلب غير مسموحة", "هذا الإجراء غير متاح لهذا الرابط."),
    413: ("الملف كبير جداً", "حجم الملفات المرفوعة يتجاوز الحد المسموح (16 ميجابايت)."),
    429: ("محاولات كثيرة", "يرجى الانتظار قليلاً ثم المحاولة مرة أخرى."),
    500: ("خطأ في الخادم", "حدث خطأ غير متوقع. تم تسجيل المشكلة، حاول مرة أخرى لاحقاً."),
}


def create_app(config_class=None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class or get_config())

    if not app.debug and app.config["SECRET_KEY"] == DEV_SECRET_KEY:
        raise RuntimeError("SECRET_KEY must be set to a strong random value in production.")

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)
    app.jinja_env.globals["csrf_token"] = get_csrf_token
    register_template_helpers(app)
    app.before_request(protect_csrf)

    from app.blueprints.admin import bp as admin_bp

    app.register_blueprint(admin_bp)

    @app.route("/")
    def index():
        # Placeholder until the public storefront is built (Phase 3).
        return redirect(url_for("admin.dashboard"))

    _register_context(app)
    _register_security_headers(app)
    _register_error_handlers(app)
    return app


def _register_context(app: Flask) -> None:
    from app.models import OrderStatus

    @app.context_processor
    def inject_globals():
        return {
            "store_name": app.config["STORE_NAME"],
            "order_statuses": [s.value for s in OrderStatus],
        }


def _register_security_headers(app: Flask) -> None:
    @app.after_request
    def set_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        if request.blueprint == "admin":
            response.headers["Cache-Control"] = "no-store"
        return response


def _register_error_handlers(app: Flask) -> None:
    @app.errorhandler(HTTPException)
    def handle_http_error(exc: HTTPException):
        code = exc.code or 500
        if code >= 500:
            db.session.rollback()
        title, message = ERROR_TEXTS.get(code, ("حدث خطأ", "تعذر إكمال الطلب."))
        return render_template("errors/error.html", code=code, title=title, message=message), code