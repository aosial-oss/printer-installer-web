import os
import logging
from flask import Flask, render_template
from flask_cors import CORS
from config import Config


app = Flask(__name__)
app.config.from_object(Config)
CORS(app)


logging.basicConfig(level=logging.INFO)


# ==========================================
# WIDOKI HTML
# ==========================================


@app.route('/')
def home():
    return render_template('index.html')


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    app.run(debug=False, host='0.0.0.0', port=port)