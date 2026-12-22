import os
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

TOKEN = os.environ.get("TOKEN", "")
TELEGRAM_API = f"https://api.telegram.org/bot{TOKEN}"


def extract_message(update: dict):
    message = update.get("message") or {}
    chat = message.get("chat") or {}
    chat_id = chat.get("id")
    text = message.get("text") or ""
    return chat_id, text


def respond(text: str) -> str:
    msg = text.strip().lower()
    if not msg:
        return "أهلاً! أرسل رسالة نصية وسأرد عليك."
    if any(w in msg for w in ["hi", "hello", "hey", "مرحبا", "اهلا", "أهلا"]):
        return "أهلاً بك! كيف يمكنني مساعدتك؟"
    return f"وصلت رسالتك: {text}"


def send_telegram_reply(chat_id, text: str):
    if not TOKEN or not chat_id:
        return
    requests.post(
        f"{TELEGRAM_API}/sendMessage",
        json={"chat_id": chat_id, "text": text},
        timeout=15,
    )


@app.get("/")
def health():
    return "Bot is running", 200


@app.post("/webhook")
def webhook():
    update = request.get_json(silent=True) or {}
    chat_id, text = extract_message(update)
    reply = respond(text)
    send_telegram_reply(chat_id, reply)
    return jsonify({"ok": True})
