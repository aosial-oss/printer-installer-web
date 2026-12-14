import os
from datetime import timedelta


def _parse_admin_emails(raw: str) -> set[str]:
    return {item.strip().lower() for item in raw.split(",") if item.strip()}


class Config:
    PROJECT_ID = os.environ.get("GOOGLE_CLOUD_PROJECT", "fml-prod-reference-data")

    PORT = int(os.environ.get("PORT", 8080))
    DEBUG = os.environ.get("FLASK_DEBUG", "False").lower() == "true"

    SECRET_KEY = os.environ.get("SECRET_KEY", "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx")
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=25)

    GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx")
    ADMIN_EMAILS = _parse_admin_emails(os.environ.get("ADMIN_EMAILS", "xxxxxxxxxxxxxxxxxxxx"))

    # Cloud Run oraz Web Preview w Cloud Shell działają po HTTPS
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "True").lower() == "true"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"