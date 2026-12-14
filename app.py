import csv
import logging
import os
from pathlib import Path
from flask import Flask, jsonify, render_template
from flask_cors import CORS
from config import Config

app = Flask(__name__)
app.config.from_object(Config)
CORS(app)

logging.basicConfig(level=logging.INFO)

BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "printers-list.csv"


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None or value.strip() == "":
        return default
    return value.strip().lower() in ("true", "1", "yes", "tak", "y")


def _parse_float(value: str | None) -> float | None:
    if value is None or value.strip() == "":
        return None
    try:
        return float(value.strip().replace(",", "."))
    except ValueError:
        return None


def _detect_dialect(file_obj) -> type[csv.Dialect]:
    sample = file_obj.read(1024)
    file_obj.seek(0)
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;")
    except csv.Error:
        return csv.excel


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


def load_printers(csv_path: Path = CSV_PATH) -> list[dict]:
    if not csv_path.exists():
        logging.warning("Brak pliku CSV pod ścieżką: %s", csv_path)
        return []

    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        dialect = _detect_dialect(f)
        reader = csv.DictReader(f, dialect=dialect)
        return [p for row in reader if (p := _parse_printer_row(row))]


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/printers")
def api_printers():
    return jsonify(load_printers())


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(debug=False, host="0.0.0.0", port=port)