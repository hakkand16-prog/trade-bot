 import json
import os
from flask import Flask, request
import requests

app = Flask(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
CHAT_ID = os.environ.get("CHAT_ID", "")
WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET", "")


def format_message(data: dict) -> str:
    # Örnek: TradingView veya özel JSON alanları varsa okunaklı özetle
    if {"symbol", "price"} <= data.keys():
        side = data.get("side", "ALARM")
        text = f"🚨 {side}: {data['symbol']} @ {data['price']}"
        if "note" in data:
            text += f"\nNot: {data['note']}"
        return text

    pretty = json.dumps(data, ensure_ascii=False, indent=2)
    return pretty[:4000] + ("..." if len(pretty) > 4000 else "")


@app.route("/webhook", methods=["POST"])
def webhook():
    if WEBHOOK_SECRET:
        provided = request.headers.get("X-Webhook-Secret", "")
        if provided != WEBHOOK_SECRET:
            return "Yetkisiz", 401

    if not BOT_TOKEN or not CHAT_ID:
        return "Bot ayarları eksik", 500

    data_json = request.get_json(silent=True)
    if not isinstance(data_json, dict):
        return "Geçersiz veri", 400

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": format_message(data_json),
    }

    try:
        resp = requests.post(url, json=payload, timeout=10)
        resp.raise_for_status()
    except requests.RequestException as exc:
        app.logger.error("Telegram gönderim hatası: %s", exc)
        return "Telegram hatası", 502

    return "OK", 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
