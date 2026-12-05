"""Admin: product & variant management."""
import re
from decimal import Decimal, InvalidOperation

from flask import current_app, flash, redirect, render_template, request, url_for
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload, selectinload

from app.blueprints.admin import bp
from app.extensions import db
from app.models import Category, OrderItem, Product, ProductVariant
from app.utils.uploads import delete_image, save_image, validate_image

SPEC_KEYS = ("material", "weight", "usage_level", "target_sport")
MAX_VARIANTS = 60
HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
KEY_RE = re.compile(r"^\d{1,4}$")


# --------------------------------------------------------------------------
# List
# --------------------------------------------------------------------------
@bp.get("/products")
def products():
    q = request.args.get("q", "").strip()
    category_id = request.args.get("category", type=int)

    stmt = (
        select(Product)
        .options(joinedload(Product.category), selectinload(Product.variants))
        .order_by(Product.id.desc())
    )
    if q:
        stmt = stmt.where(Product.name_ar.contains(q, autoescape=True))
    if category_id:
        stmt = stmt.where(Product.category_id == category_id)

    page = db.paginate(
        stmt,
        page=request.args.get("page", 1, type=int),
        per_page=current_app.config["ADMIN_PER_PAGE"],
        error_out=False,
    )
    categories = db.session.scalars(select(Category).order_by(Category.id)).all()
    args = {k: v for k, v in (("q", q), ("category", category_id)) if v}
    return render_template(
        "admin/products_list.html", page=page, categories=categories, q=q, category_id=category_id, args=args
    )


# --------------------------------------------------------------------------
# Create / Edit
# --------------------------------------------------------------------------
@bp.route("/products/new", methods=["GET", "POST"])
def product_create():
    return _product_form(None)


@bp.route("/products/<int:product_id>/edit", methods=["GET", "POST"])
def product_edit(product_id):
    return _product_form(db.get_or_404(Product, product_id))


def _product_form(product):
    categories = db.session.scalars(select(Category).order_by(Category.id)).all()
    existing = {v.id: v for v in product.variants} if product else {}

    if request.method == "GET":
        variants = [_variant_to_dict(v) for v in product.variants] if product else []
        return _render_form(product, categories, _form_from_product(product), variants)

    form, price, errors = _validate_product_fields(request.form, {c.id for c in categories})
    rows, variant_errors = _parse_variant_rows(request.form, request.files, existing)
    errors += variant_errors

    if errors:
        for message in errors:
            flash(message, "error")
        if any(r["file"] and r["file"].filename for r in rows):
            flash("يرجى إعادة اختيار صور المتغيرات قبل الحفظ.", "warning")
        return _render_form(product, categories, form, _rows_for_template(rows, existing)), 422

    saved_files, obsolete_files, warnings = [], [], []
    try:
        if product is None:
            product = Product()
            db.session.add(product)
        product.name_ar = form["name_ar"]
        product.description_ar = form["description_ar"] or None
        product.category_id = form["category_id"]
        product.base_price = price
        product.is_active = form["is_active"]
        product.specs_json = {k: v for k, v in form["specs"].items() if v}

        kept_ids = set()
        for row in rows:
            variant = existing.get(row["id"])
            is_new = variant is None
            if is_new:
                variant = ProductVariant()
            else:
                kept_ids.add(variant.id)

            variant.color_name_ar = row["color_name_ar"]
            variant.color_hex = row["color_hex"].lower()
            variant.size = row["size"]
            variant.stock_quantity = row["stock"]

            if row["file"] and row["file"].filename:
                new_path = save_image(row["file"])
                saved_files.append(new_path)
                if variant.image_url:
                    obsolete_files.append(variant.image_url)
                variant.image_url = new_path

            if is_new:
                product.variants.append(variant)

        for variant_id, variant in existing.items():
            if variant_id in kept_ids:
                continue
            if _variant_has_orders(variant_id):
                # Order history references it (FK RESTRICT) -> keep the row, zero the stock.
                variant.stock_quantity = 0
                warnings.append(
                    f"تعذر حذف المتغير ({variant.color_name_ar} / {variant.size}) "
                    "لأنه مرتبط بطلبات سابقة؛ تم تصفير مخزونه بدلاً من ذلك."
                )
            else:
                obsolete_files.append(variant.image_url)
                product.variants.remove(variant)

        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        for path in saved_files:
            delete_image(path)
        flash("تعذر الحفظ: يوجد تعارض في المتغيرات (لون + مقاس مكرر).", "error")
        return _render_form(product, categories, form, _rows_for_template(rows, existing)), 422
    except Exception:
        db.session.rollback()
        for path in saved_files:
            delete_image(path)
        raise

    for path in obsolete_files:
        delete_image(path)
    flash("تم حفظ المنتج بنجاح.", "success")
    for message in warnings:
        flash(message, "warning")
    return redirect(url_for("admin.products"))


def _render_form(product, categories, form, variants):
    return render_template(
        "admin/product_form.html", product=product, categories=categories, form=form, variants=variants
    )


def _form_from_product(product):
    if product is None:
        return {
            "name_ar": "", "description_ar": "", "category_id": None,
            "base_price": "", "is_active": True, "specs": {},
        }
    return {
        "name_ar": product.name_ar,
        "description_ar": product.description_ar or "",
        "category_id": product.category_id,
        "base_price": str(product.base_price),
        "is_active": product.is_active,
        "specs": product.specs_json or {},
    }


def _variant_to_dict(variant):
    return {
        "id": variant.id,
        "color_name_ar": variant.color_name_ar,
        "color_hex": variant.color_hex,
        "size": variant.size,
        "stock_quantity": variant.stock_quantity,
        "image_url": variant.image_url,
    }


def _rows_for_template(rows, existing):
    result = []
    for r in rows:
        current = existing.get(r["id"])
        result.append({
            "id": r["id"],
            "color_name_ar": r["color_name_ar"],
            "color_hex": r["color_hex"],
            "size": r["size"],
            "stock_quantity": r["stock_raw"],
            "image_url": current.image_url if current else None,
        })
    return result


# --------------------------------------------------------------------------
# Validation
# --------------------------------------------------------------------------
def _validate_product_fields(form, valid_category_ids):
    values = {
        "name_ar": form.get("name_ar", "").strip(),
        "description_ar": form.get("description_ar", "").strip(),
        "category_id": form.get("category_id", type=int),
        "base_price": form.get("base_price", "").strip(),
        "is_active": form.get("is_active") == "on",
        "specs": {key: form.get(f"spec_{key}", "").strip()[:100] for key in SPEC_KEYS},
    }
    errors = []
    if not values["name_ar"]:
        errors.append("اسم المنتج مطلوب.")
    elif len(values["name_ar"]) > 200:
        errors.append("اسم المنتج طويل جداً (الحد الأقصى 200 حرف).")
    if values["category_id"] not in valid_category_ids:
        errors.append("يرجى اختيار قسم صحيح.")

    price = None
    try:
        price = Decimal(values["base_price"]).quantize(Decimal("0.01"))
        if price < 0 or price > Decimal("9999999.99"):
            raise InvalidOperation
    except InvalidOperation:
        price = None
        errors.append("السعر غير صالح.")
    return values, price, errors


def _parse_variant_rows(form, files, existing):
    rows, errors, seen = [], [], set()
    keys = [k for k in form.getlist("variant_keys") if KEY_RE.match(k)][:MAX_VARIANTS]

    for position, key in enumerate(keys, start=1):
        label = f"المتغير رقم {position}: "
        raw_id = _to_int(form.get(f"v_{key}_id"))
        color_name = form.get(f"v_{key}_color_name_ar", "").strip()
        color_hex = form.get(f"v_{key}_color_hex", "").strip()
        size = form.get(f"v_{key}_size", "").strip()
        stock_raw = form.get(f"v_{key}_stock_quantity", "").strip()
        stock = _to_int(stock_raw)
        upload = files.get(f"v_{key}_image")

        if not color_name or len(color_name) > 50:
            errors.append(label + "اسم اللون مطلوب (حتى 50 حرفاً).")
        if not HEX_RE.match(color_hex):
            errors.append(label + "قيمة اللون غير صالحة.")
        if not size or len(size) > 30:
            errors.append(label + "المقاس/الوزن مطلوب (حتى 30 حرفاً).")
        if stock is None or stock < 0 or stock > 1_000_000:
            errors.append(label + "الكمية يجب أن تكون رقماً صحيحاً ≥ 0.")
        image_error = validate_image(upload)
        if image_error:
            errors.append(label + image_error)

        pair = (color_name.casefold(), size.casefold())
        if color_name and size:
            if pair in seen:
                errors.append(label + "تركيبة اللون والمقاس مكررة.")
            seen.add(pair)

        rows.append({
            "id": raw_id if raw_id in existing else None,
            "color_name_ar": color_name, "color_hex": color_hex or "#000000",
            "size": size, "stock": stock or 0, "stock_raw": stock_raw, "file": upload,
        })

    if not rows:
        errors.append("أضف متغيراً واحداً على الأقل (لون + مقاس).")
    return rows, errors


def _to_int(value):
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def _variant_has_orders(variant_id) -> bool:
    return db.session.scalar(
        select(OrderItem.id).where(OrderItem.variant_id == variant_id).limit(1)
    ) is not None


# --------------------------------------------------------------------------
# Delete
# --------------------------------------------------------------------------
@bp.post("/products/<int:product_id>/delete")
def product_delete(product_id):
    product = db.get_or_404(Product, product_id)

    has_orders = db.session.scalar(
        select(OrderItem.id)
        .join(ProductVariant, OrderItem.variant_id == ProductVariant.id)
        .where(ProductVariant.product_id == product_id)
        .limit(1)
    )
    if has_orders is not None:
        flash("لا يمكن حذف منتج مرتبط بطلبات سابقة. يمكنك إلغاء تفعيله بدلاً من ذلك.", "error")
        return redirect(url_for("admin.products"))

    images = [v.image_url for v in product.variants]
    db.session.delete(product)
    db.session.commit()
    for path in images:
        delete_image(path)
    flash("تم حذف المنتج.", "success")
    return redirect(url_for("admin.products"))