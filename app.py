import csv
import logging
import os
from functools import wraps
from pathlib import Path
from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from flask_cors import CORS
from werkzeug.middleware.proxy_fix import ProxyFix

from auth_service import handle_google_login
from config import Config

app = Flask(__name__)
app.config.from_object(Config)
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)
CORS(app)

logging.basicConfig(level=logging.INFO)

BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "printers-list.csv"

CSV_FIELDS = [
    "nazwa",
    "ip",
    "sterownik",
    "publicUser",
    "lokalizacja",
    "mapName",
    "posX",
    "posY",
    "dostepna",
    "powodBlokady",
    "opis",
]


@app.after_request
def add_security_headers(response):
    response.headers["Cross-Origin-Opener-Policy"] = "same-origin-allow-popups"
    return response


@app.before_request
def refresh_session_lifetime():
    session.permanent = True
    if "user_email" in session:
        session.modified = True


@app.context_processor
def inject_auth_user():
    return {
        "admin_email": session.get("user_email", ""),
        "admin_name": session.get("user_name", ""),
    }


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("user_email"):
            if request.path.startswith("/api/"):
                return jsonify({"error": "Brak autoryzacji. Zaloguj się w Panelu IT."}), 401
            return redirect(url_for("login_page", next=request.path))
        return f(*args, **kwargs)

    return decorated_function


def _parse_bool(value: object, default: bool = False) -> bool:
    if isinstance(value, bool):
        return value
    if value is None or str(value).strip() == "":
        return default
    return str(value).strip().lower() in ("true", "1", "yes", "tak", "y")


def _parse_float(value: object) -> float | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    if value is None or str(value).strip() == "":
        return None
    try:
        return float(str(value).strip().replace(",", "."))
    except ValueError:
        return None


def _detect_dialect(file_obj) -> type[csv.Dialect]:
    sample = file_obj.read(1024)
    file_obj.seek(0)
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;")
    except csv.Error:
        return csv.excel


def _get_csv_delimiter(csv_path: Path = CSV_PATH) -> str:
    if not csv_path.exists():
        return ","
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        dialect = _detect_dialect(f)
        return getattr(dialect, "delimiter", ",")


def _parse_printer_row(row: dict) -> dict | None:
    clean = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
    nazwa = clean.get("nazwa", "")
    ip = clean.get("ip", "")
    sterownik = clean.get("sterownik", "")

    raw_avail = clean.get("dostepna") or clean.get("dostepnosc")
    dostepna = _parse_bool(raw_avail, default=True)

    if not nazwa or (dostepna and (not ip or not sterownik)):
        return None

    return {
        "nazwa": nazwa,
        "ip": ip,
        "sterownik": sterownik,
        "publicUser": _parse_bool(clean.get("publicuser"), default=False),
        "lokalizacja": clean.get("lokalizacja", ""),
        "mapName": clean.get("mapname", ""),
        "posX": _parse_float(clean.get("posx")),
        "posY": _parse_float(clean.get("posy")),
        "dostepna": dostepna,
        "powodBlokady": clean.get("powodblokady", ""),
        "opis": clean.get("opis", ""),
    }


def _build_printer_from_payload(data: dict) -> tuple[dict | None, str | None]:
    nazwa = str(data.get("nazwa") or "").strip()
    ip = str(data.get("ip") or "").strip()
    sterownik = str(data.get("sterownik") or "").strip()
    dostepna = _parse_bool(data.get("dostepna"), default=True)

    if not nazwa:
        return None, "Nazwa drukarki jest wymagana."
    if dostepna and (not ip or not sterownik):
        return None, "Dla dostępnej drukarki pola IP oraz Sterownik są wymagane."

    printer = {
        "nazwa": nazwa,
        "ip": ip,
        "sterownik": sterownik,
        "publicUser": _parse_bool(data.get("publicUser"), default=False),
        "lokalizacja": str(data.get("lokalizacja") or "").strip(),
        "mapName": str(data.get("mapName") or "").strip(),
        "posX": _parse_float(data.get("posX")),
        "posY": _parse_float(data.get("posY")),
        "dostepna": dostepna,
        "powodBlokady": str(data.get("powodBlokady") or "").strip(),
        "opis": str(data.get("opis") or "").strip(),
    }
    return printer, None


def load_printers(csv_path: Path = CSV_PATH) -> list[dict]:
    if not csv_path.exists():
        logging.warning("Brak pliku CSV pod ścieżką: %s", csv_path)
        return []

    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        dialect = _detect_dialect(f)
        reader = csv.DictReader(f, dialect=dialect)
        return [p for row in reader if (p := _parse_printer_row(row))]


def save_printers(printers: list[dict], csv_path: Path = CSV_PATH) -> None:
    delimiter = _get_csv_delimiter(csv_path)
    tmp_path = csv_path.with_suffix(".csv.tmp")

    with tmp_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS, delimiter=delimiter)
        writer.writeheader()
        for p in printers:
            row = {field: ("" if p.get(field) is None else p.get(field)) for field in CSV_FIELDS}
            writer.writerow(row)

    tmp_path.replace(csv_path)


# === WIDOKI I AUTORYZACJA ===

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/login")
def login_page():
    if session.get("user_email"):
        return redirect(url_for("admin_page"))
    return render_template("login.html")


@app.route("/api/login-google", methods=["POST"])
def login_google():
    data = request.get_json(silent=True) or {}
    success, result, code = handle_google_login(data.get("credential", ""))

    if success:
        user_data = result["user"]
        session.clear()
        session.permanent = True
        session["user_email"] = user_data["email"]
        session["user_name"] = user_data["name"]
        logging.info("Zalogowano administratora: %s", user_data["email"])

    return jsonify(result if success else {"error": result}), code


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


@app.route("/admin")
@admin_required
def admin_page():
    return render_template("admin.html")


# === API DRUKAREK ===

@app.route("/api/printers", methods=["GET"])
def api_printers():
    return jsonify(load_printers())


@app.route("/api/printers", methods=["POST"])
@admin_required
def api_add_printer():
    data = request.get_json(silent=True) or {}
    new_printer, error = _build_printer_from_payload(data)
    if error:
        return jsonify({"error": error}), 400

    printers = load_printers()
    if any(p["nazwa"].lower() == new_printer["nazwa"].lower() for p in printers):
        return jsonify({"error": "Drukarka o takiej nazwie już istnieje."}), 409

    printers.append(new_printer)
    save_printers(printers)
    return jsonify(new_printer), 201


@app.route("/api/printers/<path:printer_name>", methods=["PUT"])
@admin_required
def api_update_printer(printer_name: str):
    data = request.get_json(silent=True) or {}
    updated_printer, error = _build_printer_from_payload(data)
    if error:
        return jsonify({"error": error}), 400

    printers = load_printers()
    target_idx = next((i for i, p in enumerate(printers) if p["nazwa"] == printer_name), None)
    if target_idx is None:
        return jsonify({"error": "Nie znaleziono drukarki."}), 404

    if updated_printer["nazwa"].lower() != printer_name.lower():
        if any(p["nazwa"].lower() == updated_printer["nazwa"].lower() for p in printers):
            return jsonify({"error": "Drukarka o takiej nazwie już istnieje."}), 409

    printers[target_idx] = updated_printer
    save_printers(printers)
    return jsonify(updated_printer), 200


@app.route("/api/printers/<path:printer_name>", methods=["DELETE"])
@admin_required
def api_delete_printer(printer_name: str):
    printers = load_printers()
    remaining = [p for p in printers if p["nazwa"] != printer_name]
    if len(remaining) == len(printers):
        return jsonify({"error": "Nie znaleziono drukarki."}), 404

    save_printers(remaining)
    return jsonify({"deleted": printer_name}), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", Config.PORT))
    app.run(debug=Config.DEBUG, host="0.0.0.0", port=port)