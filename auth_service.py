import logging
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests
from config import Config


def verify_google_token(token: str) -> dict | None:
    """Weryfikuje token JWT z Google Identity Services."""
    if not token:
        return None
    try:
        return id_token.verify_oauth2_token(
            token,
            google_requests.Request(),
            Config.GOOGLE_CLIENT_ID,
        )
    except ValueError as e:
        logging.error("Błąd weryfikacji tokena Google: %s", e)
        return None


def is_admin_authorized(email: str) -> bool:
    """
    Sprawdza, czy użytkownik ma dostęp do Panelu IT.
    Teraz: whitelista adresów e-mail z Config.ADMIN_EMAILS.
    Docelowo: zapytanie do Google Cloud Identity / Directory API (grupa dynamiczna).
    """
    if not email:
        return False
    normalized = email.strip().lower()
    allowed = {e.strip().lower() for e in Config.ADMIN_EMAILS if e.strip()}
    return normalized in allowed


def handle_google_login(token: str) -> tuple[bool, dict | str, int]:
    """Weryfikuje konto Google i sprawdza whitelistę."""
    google_data = verify_google_token(token)
    if not google_data:
        return False, "Nieprawidłowy lub wygasły token Google.", 401

    if not google_data.get("email_verified", False):
        return False, "Adres e-mail na koncie Google nie jest zweryfikowany.", 403

    email = (google_data.get("email") or "").strip().lower()
    name = google_data.get("name") or google_data.get("given_name") or email

    if not is_admin_authorized(email):
        logging.warning("Odmowa dostępu do Panelu IT dla: %s", email)
        return False, f"Brak uprawnień dla konta {email}.", 403

    return True, {
        "user": {
            "email": email,
            "name": name,
        }
    }, 200