"""SQLAlchemy models for the sportswear & fitness equipment store."""
import enum
from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, UniqueConstraint
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


def utcnow() -> datetime:
    """Timezone-aware UTC now (stored as UTC in MySQL DATETIME)."""
    return datetime.now(timezone.utc)


# --------------------------------------------------------------------------
# Enums (the DB stores the human-readable .value strings)
# --------------------------------------------------------------------------
class PaymentMethod(str, enum.Enum):
    COD = "COD"
    VODAFONE_CASH = "Vodafone Cash"
    INSTAPAY = "InstaPay"


class OrderStatus(str, enum.Enum):
    PENDING = "Pending"
    CONFIRMED = "Confirmed"
    SHIPPED = "Shipped"
    DELIVERED = "Delivered"
    CANCELLED = "Cancelled"


def _enum_values(enum_cls):
    return [member.value for member in enum_cls]


# --------------------------------------------------------------------------
# Admins
# --------------------------------------------------------------------------
class Admin(db.Model):
    __tablename__ = "admins"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), nullable=False, unique=True)
    email = db.Column(db.String(120), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    def __repr__(self) -> str:
        return f"<Admin {self.username}>"

# --------------------------------------------------------------------------
# Customers (Storefront Accounts)
# --------------------------------------------------------------------------
class Customer(db.Model):
    __tablename__ = "customers"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), nullable=False, unique=True, index=True)
    phone = db.Column(db.String(20), nullable=False, index=True)
    governorate = db.Column(db.String(60), nullable=True)
    address = db.Column(db.Text, nullable=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    def __repr__(self) -> str:
        return f"<Customer {self.email}>"


# --------------------------------------------------------------------------
# Categories
# --------------------------------------------------------------------------
class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name_ar = db.Column(db.String(100), nullable=False, unique=True)
    slug = db.Column(db.String(120), nullable=False, unique=True, index=True)

    products = db.relationship("Product", back_populates="category", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<Category {self.slug}>"


# --------------------------------------------------------------------------
# Products
# --------------------------------------------------------------------------
class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(
        db.Integer,
        db.ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    name_ar = db.Column(db.String(200), nullable=False)
    description_ar = db.Column(db.Text, nullable=True)
    base_price = db.Column(db.Numeric(10, 2), nullable=False)  # EGP
    # Example: {"material": "...", "weight": "...", "usage_level": "...", "target_muscle": "..."}
    # Reserved for the AI Product Comparison & AI Fitness Assistant features.
    specs_json = db.Column(db.JSON, nullable=True, default=dict)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    category = db.relationship("Category", back_populates="products")
    variants = db.relationship(
        "ProductVariant",
        back_populates="product",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="ProductVariant.id",
    )

    __table_args__ = (
        CheckConstraint("base_price >= 0", name="ck_products_base_price_nonneg"),
    )

    @property
    def total_stock(self) -> int:
        return sum(v.stock_quantity for v in self.variants)

    def __repr__(self) -> str:
        return f"<Product {self.id} {self.name_ar}>"


# --------------------------------------------------------------------------
# ProductVariants (one row per color + size, with its own stock and image)
# --------------------------------------------------------------------------
class ProductVariant(db.Model):
    __tablename__ = "product_variants"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(
        db.Integer,
        db.ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    color_name_ar = db.Column(db.String(50), nullable=False)
    color_hex = db.Column(db.String(7), nullable=False, default="#000000")  # e.g. "#FF5733"
    size = db.Column(db.String(30), nullable=False)  # S/M/L/XL, or "20kg" / "Standard"
    stock_quantity = db.Column(db.Integer, nullable=False, default=0)
    image_url = db.Column(db.String(500), nullable=True)  # color-specific image

    product = db.relationship("Product", back_populates="variants")
    order_items = db.relationship("OrderItem", back_populates="variant", lazy="dynamic")

    __table_args__ = (
        UniqueConstraint("product_id", "color_name_ar", "size", name="uq_variant_product_color_size"),
        CheckConstraint("stock_quantity >= 0", name="ck_variants_stock_nonneg"),
    )

    @property
    def in_stock(self) -> bool:
        return self.stock_quantity > 0

    def __repr__(self) -> str:
        return f"<Variant {self.id} product={self.product_id} {self.color_name_ar}/{self.size}>"


# --------------------------------------------------------------------------
# Orders
# --------------------------------------------------------------------------
class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    customer_name = db.Column(db.String(120), nullable=False)
    customer_phone = db.Column(db.String(20), nullable=False, index=True)
    governorate = db.Column(db.String(60), nullable=False)
    address = db.Column(db.Text, nullable=False)
    notes = db.Column(db.Text, nullable=True)
    payment_method = db.Column(
        db.Enum(PaymentMethod, values_callable=_enum_values, name="payment_method"),
        nullable=False,
        default=PaymentMethod.COD,
    )
    shipping_cost = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    total_amount = db.Column(db.Numeric(10, 2), nullable=False, default=0)  # items + shipping, EGP
    status = db.Column(
        db.Enum(OrderStatus, values_callable=_enum_values, name="order_status"),
        nullable=False,
        default=OrderStatus.PENDING,
        index=True,
    )
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    items = db.relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="OrderItem.id",
    )

    def __repr__(self) -> str:
        return f"<Order {self.id} {self.status.value if self.status else None}>"


# --------------------------------------------------------------------------
# OrderItems (linked to a specific variant: product + color + size)
# --------------------------------------------------------------------------
class OrderItem(db.Model):
    __tablename__ = "order_items"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(
        db.Integer,
        db.ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    variant_id = db.Column(
        db.Integer,
        db.ForeignKey("product_variants.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    quantity = db.Column(db.Integer, nullable=False, default=1)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)  # price snapshot at purchase time

    order = db.relationship("Order", back_populates="items")
    variant = db.relationship("ProductVariant", back_populates="order_items")

    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_order_items_qty_positive"),
    )

    @property
    def line_total(self):
        return self.unit_price * self.quantity

    def __repr__(self) -> str:
        return f"<OrderItem order={self.order_id} variant={self.variant_id} x{self.quantity}>"