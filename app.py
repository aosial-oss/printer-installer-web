import csv
import logging
import os
from pathlib import Path
from flask import Flask, render_template, send_from_directory
from flask_cors import CORS
from config import Config

app = Flask(__name__)
app.config.from_object(Config)
CORS(app)

logging.basicConfig(level=logging.INFO)

BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "printers-list.csv"


def _parse_bool(value: str | None) -> bool:
    if value is None:
        return False
    return value.strip().lower() in ("true", "1", "yes", "tak", "y")


def load_printers(csv_path: Path = CSV_PATH) -> list[dict]:
    if not csv_path.exists():
        return []

    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        sample = f.read(1024)
        f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;")
        except csv.Error:
            dialect = csv.excel

        reader = csv.DictReader(f, dialect=dialect)
        printers = []
        for row in reader:
            nazwa = (row.get("nazwa") or "").strip()
            ip = (row.get("ip") or "").strip()
            if not nazwa or not ip:
                continue

            printers.append({
                "nazwa": nazwa,
                "ip": ip,
                "sterownik": (row.get("sterownik") or "").strip(),
                "publicUser": _parse_bool(row.get("publicUser")),
                "lokalizacja": (row.get("lokalizacja") or "").strip(),
            })

    return printers


@app.route("/app.js")
def serve_app_js():
    return send_from_directory(BASE_DIR, "app.js", mimetype="application/javascript")


@app.route("/")
def home():
    printers = load_printers()
    return render_template("index.html", printers=printers)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(debug=False, host="0.0.0.0", port=port)