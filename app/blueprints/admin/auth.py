from flask import flash, g, redirect, render_template, request, session, url_for
from sqlalchemy import select

from app.blueprints.admin import bp
from app.extensions import db
from app.models import Admin
from app.utils.security import LoginThrottle, is_safe_next

throttle = LoginThrottle(max_attempts=500, window_seconds=600)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.admin:
        return redirect(url_for("admin.dashboard"))

    next_url = request.values.get("next", "")

    if request.method == "POST":
        client = request.remote_addr or "unknown"
        if throttle.is_blocked(client):
            flash("محاولات تسجيل دخول فاشلة كثيرة. حاول مرة أخرى بعد عدة دقائق.", "error")
            return render_template("admin/login.html", next=next_url), 429

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        admin = db.session.execute(select(Admin).where(Admin.username == username)).scalar_one_or_none()

        if admin and admin.check_password(password):
            throttle.reset(client)
            session.clear()  # prevents session fixation
            session["admin_id"] = admin.id
            session.permanent = True
            return redirect(next_url if is_safe_next(next_url) else url_for("admin.dashboard"))

        throttle.register_failure(client)
        flash("اسم المستخدم أو كلمة المرور غير صحيحة.", "error")
        return render_template("admin/login.html", next=next_url, username=username), 401

    return render_template("admin/login.html", next=next_url)


@bp.post("/logout")
def logout():
    session.clear()
    flash("تم تسجيل الخروج بنجاح.", "success")
    return redirect(url_for("admin.login"))