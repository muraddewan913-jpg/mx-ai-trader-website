import os
import time
import requests
from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": ["https://muraddewan913-jpg.github.io"]}})

API_KEY = os.getenv("TWELVE_DATA_API_KEY", "")
CACHE = {"at": 0, "data": None}
CACHE_SECONDS = 30

@app.get("/")
def home():
    return jsonify({"service": "MX AI TRADER backend", "status": "running"})

@app.get("/api/candles")
def candles():
    if not API_KEY:
        return jsonify({"status": "error", "message": "Server API key is not configured"}), 503

    symbol = request.args.get("symbol", "EUR/USD")
    interval = request.args.get("interval", "1min")
    if symbol != "EUR/USD" or interval != "1min":
        return jsonify({"status": "error", "message": "Only EUR/USD 1min is enabled"}), 400

    now = time.time()
    if CACHE["data"] is not None and now - CACHE["at"] < CACHE_SECONDS:
        return jsonify(CACHE["data"])

    try:
        response = requests.get(
            "https://api.twelvedata.com/time_series",
            params={"symbol": "EUR/USD", "interval": "1min",
                    "outputsize": 100, "order": "desc", "apikey": API_KEY},
            timeout=20,
        )
        data = response.json()
        if response.status_code != 200 or data.get("status") == "error":
            return jsonify({"status": "error",
                            "message": data.get("message", "Market data provider error")}), 502
        values = data.get("values")
        if not isinstance(values, list) or not values:
            return jsonify({"status": "error", "message": "No candle data returned"}), 502
        result = {"status": "ok", "provider": "Twelve Data",
                  "symbol": "EUR/USD", "interval": "1min",
                  "meta": data.get("meta", {}), "values": values,
                  "retrieved_at": int(now)}
        CACHE["at"], CACHE["data"] = now, result
        return jsonify(result)
    except requests.RequestException:
        return jsonify({"status": "error", "message": "Could not reach market data provider"}), 502
    except ValueError:
        return jsonify({"status": "error", "message": "Invalid provider response"}), 502

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "10000")))
