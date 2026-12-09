import os
from datetime import timedelta

class Config:
    PROJECT_ID = os.environ.get("GOOGLE_CLOUD_PROJECT", "fml-prod-reference-data")

    PORT = int(os.environ.get("PORT", 8080))
    DEBUG = os.environ.get("FLASK_DEBUG", "False").lower() == "true"

    SECRET_KEY = os.environ.get("SECRET_KEY", "")
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=25)

    # Cloud Run oraz Web Preview w Cloud Shell działają po HTTPS
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "True").lower() == "true"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"