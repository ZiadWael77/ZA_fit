"""Application configuration, driven entirely by environment variables."""
import os
from datetime import timedelta
from urllib.parse import quote_plus

from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

DEV_SECRET_KEY = "dev-only-insecure-key"


def _build_db_uri(include_database: bool = True) -> str:
    """Build a PyMySQL connection URI from DB_* environment variables."""
    user = quote_plus(os.getenv("DB_USER", "root"))
    password = quote_plus(os.getenv("DB_PASSWORD", ""))
    host = os.getenv("DB_HOST", "127.0.0.1")
    port = os.getenv("DB_PORT", "3306")
    name = os.getenv("DB_NAME", "sportswear_store")

    base = f"mysql+pymysql://{user}:{password}@{host}:{port}"
    if include_database:
        return f"{base}/{name}?charset=utf8mb4"
    return f"{base}/?charset=utf8mb4"


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", DEV_SECRET_KEY)
    STORE_NAME = os.getenv("STORE_NAME", "ZA Fit")

    # Database
    DB_NAME = os.getenv("DB_NAME", "sportswear_store")
    SQLALCHEMY_DATABASE_URI = _build_db_uri(include_database=True)
    SERVER_URI = _build_db_uri(include_database=False)  # used by init_db.py
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 280}

    # Sessions / cookies
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = False  # True in ProductionConfig (requires HTTPS)

    # Uploads
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "app", "static", "uploads", "products")
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # whole request (many variant images)
    MAX_IMAGE_BYTES = 4 * 1024 * 1024      # per image
    ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}

    # Store / admin
    CURRENCY = "EGP"
    JSON_AS_ASCII = False
    LOW_STOCK_THRESHOLD = int(os.getenv("LOW_STOCK_THRESHOLD", "5"))
    ADMIN_PER_PAGE = 20

    # Default admin (consumed by init_db.py)
    ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
    ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@example.com")
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
    
    # Storefront
    CART_MAX_QTY_PER_ITEM = 10
    VODAFONE_CASH_NUMBER = os.getenv("VODAFONE_CASH_NUMBER", "01000000000")
    INSTAPAY_ADDRESS = os.getenv("INSTAPAY_ADDRESS", "zafit@instapay")

    # AI (Google Gemini). Leave GEMINI_API_KEY empty to run in fallback mode.
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    AI_MODEL = os.getenv("AI_MODEL", "gemini-3.1-flash-lite")
    AI_TIMEOUT_SECONDS = int(os.getenv("AI_TIMEOUT_SECONDS", "25"))
    AI_RATE_LIMIT_REQUESTS = int(os.getenv("AI_RATE_LIMIT_REQUESTS", "30"))  # per IP, per 10 minutes
    AI_MAX_MESSAGE_CHARS = 500
    AI_MAX_HISTORY_TURNS = 8
    AI_CATALOG_LIMIT = 30  # max products sent to the model per assistant question


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True


config_by_name = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
}


def get_config() -> type[Config]:
    return config_by_name.get(os.getenv("FLASK_ENV", "development"), DevelopmentConfig)
