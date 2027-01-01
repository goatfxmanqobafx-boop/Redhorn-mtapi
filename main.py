import os
from flask import Flask, request, jsonify

app = Flask(__name__)

# ALL SYMBOLS for REDHORN
SYMBOLS = [
    "EURUSD", "GBPUSD", "USDJPY", "USDCHF", "AUDUSD", "USDCAD", "NZDUSD",
    "EURGBP", "EURJPY", "GBPJPY", "AUDJPY",
    "XAUUSD", "XAGUSD",
    "BTCUSD", "ETHUSD",
    "US30", "NAS100", "SPX500", "US100", "UK100",
    "USOIL", "UKOIL"
]

@app.route("/")
def home():
    return "REDHORN is running"

@app.route("/symbols")
def symbols():
    return jsonify({"symbols": SYMBOLS})

@app.route("/buy", methods=["POST"])
def buy():
    data = request.json
    symbol = data.get("symbol", "EURUSD")
    volume = data.get("volume", 0.01)
    if symbol not in SYMBOLS:
        return jsonify({"status": "error", "message": "Symbol not in list"})
    # mtapi.one code will go here
    return jsonify({"status": "ok", "action": "buy", "symbol": symbol, "volume": volume})

@app.route("/sell", methods=["POST"])
def sell():
    data = request.json
    symbol = data.get("symbol", "EURUSD")
    volume = data.get("volume", 0.01)
    if symbol not in SYMBOLS:
        return jsonify({"status": "error", "message": "Symbol not in list"})
    return jsonify({"status": "ok", "action": "sell", "symbol": symbol, "volume": volume})

@app.route("/status")
def status():
    return jsonify({"connected": True, "api": "mtapi.one", "symbols": len(SYMBOLS)})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
