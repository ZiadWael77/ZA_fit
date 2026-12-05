"""Public storefront pages."""
import json

from app.models import Category, Customer, Order, OrderItem, PaymentMethod, Product, ProductVariant
from flask import abort, redirect, render_template, request, session, url_for
from sqlalchemy import select
from sqlalchemy.orm import joinedload, selectinload

from app.blueprints.store import bp
from app.extensions import db
from app.models import Category, Order, OrderItem, PaymentMethod, Product, ProductVariant
from app.services.cart import normalize_items
from app.services.catalog import card_data, variants_payload
from app.services.checkout import CheckoutError, place_order, validate_customer
from app.services.shipping import GOVERNORATES

PER_PAGE = 12
SPEC_LABELS = (
    ("material", "الخامة"),
    ("weight", "الوزن"),
    ("usage_level", "مستوى الاستخدام"),
    ("target_sport", "الرياضة المستهدفة"),
)


@bp.get("/")
def home():
    slug = request.args.get("category", "").strip()
    stmt = (
        select(Product)
        .where(Product.is_active.is_(True))
        .options(selectinload(Product.variants))
        .order_by(Product.id.desc())
    )
    active_category = None
    if slug:
        active_category = db.session.scalar(select(Category).where(Category.slug == slug))
        if active_category:
            stmt = stmt.where(Product.category_id == active_category.id)

    page = db.paginate(stmt, page=request.args.get("page", 1, type=int), per_page=PER_PAGE, error_out=False)
    return render_template(
        "store/home.html",
        cards=[card_data(p) for p in page.items],
        page=page,
        active_category=active_category,
        args={"category": slug} if active_category else {},
    )


@bp.get("/product/<int:product_id>")
def product_detail(product_id):
    product = db.session.scalars(
        select(Product)
        .where(Product.id == product_id, Product.is_active.is_(True))
        .options(selectinload(Product.variants), joinedload(Product.category))
    ).first()
    if product is None:
        abort(404)

    specs = product.specs_json or {}
    spec_rows = [(label, specs[key]) for key, label in SPEC_LABELS if specs.get(key)]
    return render_template(
        "store/product.html", product=product, spec_rows=spec_rows, variants=variants_payload(product)
    )


@bp.get("/cart")
def cart():
    return render_template("store/cart.html")

def get_current_customer():
    cid = session.get("customer_id")
    return db.session.get(Customer, cid) if cid else None


def _checkout_context(form=None, errors=None):
    default_form = {"payment_method": PaymentMethod.COD.value}
    customer = get_current_customer()
    if customer and not form:
        default_form.update({
            "customer_name": customer.full_name,
            "customer_phone": customer.phone,
            "governorate": customer.governorate or "",
            "address": customer.address or "",
        })
    return {
        "governorates": GOVERNORATES,
        "payment_methods": [m.value for m in PaymentMethod],
        "form": form or default_form,
        "errors": errors or [],
    }


@bp.get("/checkout")
def checkout():
    return render_template("store/checkout.html", **_checkout_context())


@bp.post("/checkout")
def checkout_submit():
    # Honeypot: real users never fill this hidden field.
    if request.form.get("website"):
        return redirect(url_for("store.home"))

    customer, errors = validate_customer(request.form)

    raw_cart = request.form.get("cart_json", "")
    try:
        items = normalize_items(json.loads(raw_cart)) if 0 < len(raw_cart) < 10_000 else {}
    except ValueError:
        items = {}
    if not items:
        errors.append("سلة التسوق فارغة.")

    if not errors:
        try:
            order = place_order(customer, items)
        except CheckoutError as exc:
            errors.extend(exc.messages)
        else:
            owned = session.get("my_orders", [])
            session["my_orders"] = (owned + [order.id])[-5:]
            return redirect(url_for("store.order_confirmation", order_id=order.id))

    return render_template("store/checkout.html", **_checkout_context(customer, errors)), 422


@bp.get("/order/<int:order_id>/confirmation")
def order_confirmation(order_id):
    # Only the browser session that placed the order may view it (order IDs are guessable).
    if order_id not in session.get("my_orders", []):
        abort(404)
    order = db.session.scalars(
        select(Order)
        .where(Order.id == order_id)
        .options(selectinload(Order.items).joinedload(OrderItem.variant).joinedload(ProductVariant.product))
    ).first()
    if order is None:
        abort(404)
    return render_template("store/confirmation.html", order=order)

# --------------------------------------------------------------------------
# Customer Authentication (Sign In / Sign Up / Profile)
# --------------------------------------------------------------------------
@bp.route("/register", methods=["GET", "POST"])
def register():
    if get_current_customer():
        return redirect(url_for("store.account"))

    errors = []
    form = {}
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        governorate = request.form.get("governorate", "").strip()
        address = request.form.get("address", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        form = {"full_name": full_name, "email": email, "phone": phone, "governorate": governorate, "address": address}

        if len(full_name) < 3:
            errors.append("يرجى إدخال الاسم بالكامل (3 أحرف على الأقل).")
        if "@" not in email or "." not in email:
            errors.append("يرجى إدخال بريد إلكتروني صحيح.")
        if len(phone) < 10:
            errors.append("يرجى إدخال رقم هاتف صحيح.")
        if len(password) < 6:
            errors.append("كلمة المرور يجب أن تكون 6 أحرف على الأقل.")
        if password != confirm_password:
            errors.append("كلمتا المرور غير متطابقتين.")

        if not errors:
            exists = db.session.scalar(select(Customer).where(Customer.email == email))
            if exists:
                errors.append("هذا البريد الإلكتروني مسجل بالفعل. يمكنك تسجيل الدخول مباشرة.")
            else:
                customer = Customer(
                    full_name=full_name,
                    email=email,
                    phone=phone,
                    governorate=governorate or None,
                    address=address or None,
                )
                customer.set_password(password)
                db.session.add(customer)
                db.session.commit()
                session["customer_id"] = customer.id
                session["customer_name"] = customer.full_name
                return redirect(url_for("store.account"))

    return render_template("store/register.html", errors=errors, form=form, governorates=GOVERNORATES), (422 if errors else 200)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if get_current_customer():
        return redirect(url_for("store.account"))

    errors = []
    email = ""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        customer = db.session.scalar(select(Customer).where(Customer.email == email))
        if customer is None or not customer.check_password(password):
            errors.append("البريد الإلكتروني أو كلمة المرور غير صحيحة.")
        else:
            session["customer_id"] = customer.id
            session["customer_name"] = customer.full_name
            return redirect(url_for("store.account"))

    return render_template("store/login.html", errors=errors, email=email), (422 if errors else 200)


@bp.route("/account", methods=["GET", "POST"])
def account():
    customer = get_current_customer()
    if not customer:
        return redirect(url_for("store.login"))

    saved = False
    errors = []
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        phone = request.form.get("phone", "").strip()
        governorate = request.form.get("governorate", "").strip()
        address = request.form.get("address", "").strip()

        if len(full_name) < 3:
            errors.append("يرجى إدخال الاسم بالكامل.")
        if len(phone) < 10:
            errors.append("يرجى إدخال رقم هاتف صحيح.")

        if not errors:
            customer.full_name = full_name
            customer.phone = phone
            customer.governorate = governorate or None
            customer.address = address or None
            db.session.commit()
            session["customer_name"] = customer.full_name
            saved = True

    orders = db.session.scalars(
        select(Order).where(Order.customer_phone == customer.phone).order_by(Order.id.desc())
    ).all()
    return render_template(
        "store/account.html", customer=customer, orders=orders, saved=saved, errors=errors, governorates=GOVERNORATES
    )


@bp.post("/logout")
def logout():
    session.pop("customer_id", None)
    session.pop("customer_name", None)
    return redirect(url_for("store.home"))