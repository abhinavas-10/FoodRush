"""Isolated loopback demo settings for manage.py --settings=config.demo_settings."""

import os
from pathlib import Path

# Set these before loading the base settings so a local .env cannot select an
# existing database, shared Redis, or payment provider for this demo process.
os.environ.update({
    "DEBUG": "true",
    "DATABASE_URL": "",
    "REDIS_URL": "",
    "ALLOWED_HOSTS": "localhost,127.0.0.1",
    "CORS_ALLOWED_ORIGINS": "http://localhost:5173,http://localhost:5174,http://127.0.0.1:5174",
    "CSRF_TRUSTED_ORIGINS": "",
    "RAZORPAY_KEY_ID": "",
    "RAZORPAY_KEY_SECRET": "",
    "RAZORPAY_WEBHOOK_SECRET": "",
    "CLOUDINARY_CLOUD_NAME": "",
    "CLOUDINARY_API_KEY": "",
    "CLOUDINARY_API_SECRET": "",
})

from .settings import *  # noqa: E402,F403

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": Path(__file__).resolve().parent.parent / "foodrush-demo.sqlite3",
    }
}
