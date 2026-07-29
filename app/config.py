import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Base configuration shared by all environments."""
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")

    # MySQL connection via PyMySQL
    DB_HOST = os.environ.get("DB_HOST", "localhost")
    DB_PORT = os.environ.get("DB_PORT", "3306")
    DB_NAME = os.environ.get("DB_NAME", "polling_db")
    DB_USER = os.environ.get("DB_USER", "root")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "")

    SQLALCHEMY_DATABASE_URI = (
        f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_recycle": 280,
        "pool_pre_ping": True,
    }

    # JWT
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "dev-jwt-secret-change-in-production")
    JWT_EXPIRE_HOURS = int(os.environ.get("JWT_EXPIRE_HOURS", 24))

    # GenAI
    GENAI_PROVIDER = os.environ.get("GENAI_PROVIDER", "gemini")
    GENAI_API_KEY = os.environ.get("GENAI_API_KEY", "")
    GENAI_MODEL = os.environ.get("GENAI_MODEL", "gemini-1.5-flash")
    GENAI_MODE = os.environ.get("GENAI_MODE", "mock")  # mock | live

    # Storage
    STORAGE_MODE = os.environ.get("STORAGE_MODE", "local")
    UPLOAD_FOLDER = os.environ.get("UPLOAD_FOLDER", "uploads")

    # AWS S3 (only used when STORAGE_MODE=s3)
    AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")
    S3_BUCKET_NAME = os.environ.get("S3_BUCKET_NAME", "")

    # WTF CSRF
    WTF_CSRF_ENABLED = True


class DevelopmentConfig(Config):
    DEBUG = True
    WTF_CSRF_ENABLED = False  # Easier for REST API testing in dev


class ProductionConfig(Config):
    DEBUG = False
    WTF_CSRF_ENABLED = True


def get_config(name=None):
    env = name or os.environ.get("FLASK_ENV", "development")
    configs = {
        "development": DevelopmentConfig,
        "production": ProductionConfig,
    }
    return configs.get(env, DevelopmentConfig)
