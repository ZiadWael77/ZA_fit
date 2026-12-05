"""Standalone DB initializer: creates the database, tables, categories and the default admin.

Usage (from the project root):
    python init_db.py          # safe and idempotent
    python init_db.py --drop   # DROP all tables first (asks for confirmation)
"""
import re
import sys

from flask import Flask
from sqlalchemy import create_engine, text

from app.extensions import db
from app.models import Admin, Category  # noqa: F401  (importing registers all models)
from config import get_config

SEED_CATEGORIES = [
    {"name_ar": "ملابس رجالية رياضية", "slug": "mens-sportswear"},
    {"name_ar": "ملابس نسائية رياضية", "slug": "womens-sportswear"},
    {"name_ar": "أجهزة ومعدات الجيم", "slug": "gym-equipment"},
    {"name_ar": "إكسسوارات رياضية", "slug": "sports-accessories"},
]


def create_database_if_missing(cfg) -> None:
    if not re.fullmatch(r"[A-Za-z0-9_]+", cfg.DB_NAME):
        sys.exit("ERROR: DB_NAME may contain only letters, digits and underscores.")
    engine = create_engine(cfg.SERVER_URI)
    with engine.connect() as conn:
        conn.execute(
            text(
                f"CREATE DATABASE IF NOT EXISTS `{cfg.DB_NAME}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        )
        conn.commit()
    engine.dispose()


def seed_categories() -> None:
    created = 0
    for data in SEED_CATEGORIES:
        if not Category.query.filter_by(slug=data["slug"]).first():
            db.session.add(Category(**data))
            created += 1
    db.session.commit()
    print(f"[categories] {created} created, {len(SEED_CATEGORIES) - created} already existed.")


def seed_admin(cfg) -> None:
    if not cfg.ADMIN_PASSWORD:
        sys.exit("ERROR: ADMIN_PASSWORD is empty. Set it in your .env file first.")
    if cfg.ADMIN_PASSWORD == "change-me-now":
        print("[admin] WARNING: using the placeholder password. Change it before deploying!")

    existing = Admin.query.filter(
        (Admin.username == cfg.ADMIN_USERNAME) | (Admin.email == cfg.ADMIN_EMAIL)
    ).first()
    if existing:
        print(f"[admin] '{existing.username}' already exists, skipped.")
        return

    admin = Admin(username=cfg.ADMIN_USERNAME, email=cfg.ADMIN_EMAIL)
    admin.set_password(cfg.ADMIN_PASSWORD)
    db.session.add(admin)
    db.session.commit()
    print(f"[admin] created '{admin.username}'.")


def main() -> None:
    cfg = get_config()
    create_database_if_missing(cfg)

    app = Flask(__name__)
    app.config.from_object(cfg)
    db.init_app(app)

    with app.app_context():
        if "--drop" in sys.argv:
            if input("This will DELETE ALL DATA. Type 'yes' to continue: ").strip().lower() != "yes":
                sys.exit("Aborted.")
            db.drop_all()
            print("[db] all tables dropped.")

        db.create_all()
        print("[db] tables ready.")
        seed_categories()
        seed_admin(cfg)

    print("Done.")


if __name__ == "__main__":
    main()