from flask import Flask, request, jsonify
import os, json, logging, traceback, threading, time

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)
log = logging.getLogger("redhorn")

try:
    import pmt5api
    HAS_PMT5 = True
except Exception as e:
    log.warning(f"pmt5api not available: {e}")
    HAS_PMT5 = False

MT5_LOGIN = int(os.environ.get("MT5_LOGIN", "0") or 0)
MT5_PASSWORD = os.environ.get("MT5_PASSWORD", "")
MT5_SERVER = os.environ.get("MT5_SERVER", "")
WMTAPI_KEY = os.environ.get("WMTAPI_KEY", "")
ACCOUNT_CURRENCY = os.environ.get("ACCOUNT_CURRENCY", "USD")
TRADE_LOGS = []
MAX_LOGS = 200

SYMBOLS = ["EURUSD","GBPUSD","USDJPY","USDCHF","USDCAD","AUDUSD","NZDUSD","EURGBP","EURJPY","GBPJPY","AUDJPY","XAUUSD","XAGUSD","BTCUSD","ETHUSD","US30","NAS100","SPX500","UK100","USOIL","UKOIL","EURCHF","EURAUD","EURCAD","EURNZD","GBPAUD","GBPCAD","GBPCHF","GBPNZD","AUDCAD","AUDCHF","AUDNZD","CADCHF","CADJPY","CHFJPY","NZDJPY","NZDCHF","NZDCAD","USDZAR","EURZAR","GBPZAR","GBPSEK","EURSEK","USDSEK","USDNOK","XAUUSD","XAGUSD"]

def add_log(msg, data=None):
    entry = {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "msg": str(msg), "data": data or {}}
    TRADE_LOGS.append(entry)
    if len(TRADE_LOGS) > MAX_LOGS:
        del TRADE_LOGS[:-MAX_LOGS]
    log.info(f"{entry['time']} - {msg} - {data}")

def check_key():
    key = request.headers.get("X-API-KEY") or request.args.get("key") or (request.get_json(silent=True) or {}).get("key")
    if WMTAPI_KEY and key != WMTAPI_KEY:
        return False
    return True

def get_client():
    if not HAS_PMT5:
        return None, "pmt5api not installed"
    if not MT5_LOGIN or not MT5_PASSWORD or not MT5_SERVER:
        return None, "MT5 credentials missing in Render Env Vars"
    try:
        client = pmt5api.MetaTrader5(host="127.0.0.1", port=8001, debug=False)
        client.login(login=MT5_LOGIN, password=MT5_PASSWORD, server=MT5_SERVER)
        return client, None
    except Exception as e:
        return None, str(e)

@app.route("/")
def home():
    return jsonify({"status": "ok", "message": "REDHORN is running", "symbols_count": len(SYMBOLS), "pmt5api": HAS_PMT5})

@app.route("/symbols")
def symbols():
    return jsonify({"symbols": SYMBOLS, "count": len(SYMBOLS)})

@app.route("/status")
def status():
    if not check_key():
        return jsonify({"error": "unauthorized"}), 401
    client, err = get_client()
    if err:
        return jsonify({"connected": False, "error": err})
    try:
        info = client.account_info()
        return jsonify({"connected": True, "account": str(info)})
    except Exception as e:
        return jsonify({"connected": False, "error": str(e)})

@app.route("/tick")
def tick():
    if not check_key():
        return jsonify({"error": "unauthorized"}), 401
    symbol = (request.args.get("symbol") or "EURUSD").upper()
    client, err = get_client()
    if err:
        return jsonify({"error": err}), 500
    try:
        t = client.symbol_info_tick(symbol)
        return jsonify({"symbol": symbol, "bid": float(t.bid), "ask": float(t.ask), "time": str(t.time)})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/open-positions")
def open_positions():
    if not check_key():
        return jsonify({"error": "unauthorized"}), 401
    client, err = get_client()
    if err:
        return jsonify({"error": err}), 500
    try:
        pos = client.positions_get()
        out = []
        for p in (pos or []):
            out.append({"ticket": int(p.ticket), "symbol": p.symbol, "type": int(p.type), "volume": float(p.volume), "price_open": float(p.price_open), "profit": float(p.profit)})
        return jsonify({"positions": out, "count": len(out)})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/close-position", methods=["POST"])
def close_position():
    if not check_key():
        return jsonify({"error": "unauthorized"}), 401
    data = request.get_json(silent=True) or {}
    ticket = data.get("ticket")
    if not ticket:
        return jsonify({"error": "ticket required"}), 400
    client, err = get_client()
    if err:
        return jsonify({"error": err}), 500
    try:
        res = client.close_position(ticket=int(ticket))
        add_log("close_position", {"ticket": ticket, "result": str(res)})
        return jsonify({"success": True, "result": str(res)})
    except Exception as e:
        add_log("close_position FAILED", {"ticket": ticket, "error": str(e)})
        return jsonify({"error": str(e)}), 500

@app.route("/trade", methods=["POST"])
def trade():
    if not check_key():
        return jsonify({"error": "unauthorized"}), 401
    data = request.get_json(silent=True) or {}
    symbol = str(data.get("symbol", "EURUSD")).upper()
    action = str(data.get("action", "BUY")).upper()
    volume = float(data.get("volume", 0.01))
    sl = data.get("sl")
    tp = data.get("tp")
    client, err = get_client()
    if err:
        return jsonify({"error": err}), 500
    try:
        if action == "BUY":
            res = client.buy(symbol=symbol, volume=volume, sl=float(sl) if sl else None, tp=float(tp) if tp else None)
        elif action == "SELL":
            res = client.sell(symbol=symbol, volume=volume, sl=float(sl) if sl else None, tp=float(tp) if tp else None)
        else:
            return jsonify({"error": "action must be BUY or SELL"}), 400
        add_log("trade", {"symbol": symbol, "action": action, "volume": volume, "result": str(res)})
        return jsonify({"success": True, "result": str(res)})
    except Exception as e:
        add_log("trade FAILED", {"symbol": symbol, "action": action, "error": str(e), "trace": traceback.format_exc()[-500:]})
        return jsonify({"error": str(e)}), 500

@app.route("/logs")
def logs():
    if not check_key():
        return jsonify({"error": "unauthorized"}), 401
    return jsonify({"logs": TRADE_LOGS[-50:]})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
