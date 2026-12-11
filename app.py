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
                "sterownik": sterownik,
                "publicUser": _parse_bool(clean.get("publicuser"), default=False),
                "lokalizacja": clean.get("lokalizacja", ""),
                "mapName": clean.get("mapname", ""),
                "posX": _parse_float(clean.get("posx")),
                "posY": _parse_float(clean.get("posy")),
                "dostepnosc": dostepna,
                "powodBlokady": powod,
            })

    return printers


@app.route("/")
def home():
    printers = load_printers()
    return render_template("index.html", printers=printers)

@app.route("/api/printers")
def api_printers():
    return jsonify(load_printers())

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(debug=False, host="0.0.0.0", port=port)