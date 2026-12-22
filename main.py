import os
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

# يقرأ TOKEN من Render أولاً، وإذا لم يكن موجوداً يجرب BOT_TOKEN كاحتياط
TOKEN = (os.environ.get("TOKEN") or os.environ.get("BOT_TOKEN") or "").strip()
TELEGRAM_API = f"https://api.telegram.org/bot{TOKEN}"


def extract_message(update: dict):
    message = update.get("message") or update.get("edited_message") or {}
    chat = message.get("chat") or {}
    chat_id = chat.get("id")
    text = message.get("text") or ""
    return chat_id, text


def respond(text: str) -> str:
    t = (text or "").strip().lower()
    if not t or t in {"/start", "start", "hi", "hello", "مرحبا", "اهلا", "أهلا"}:
        return (
            "أهلاً بك في خدمة العملاء! كيف يمكنني مساعدتك؟\n"
            "• حالة الطلب\n"
            "• الشكاوى\n"
            "• ساعات العمل"
        )
    if any(k in t for k in ["طلب", "حالة", "شحن", "توصيل", "order", "status", "track"]):
        return "لمعرفة حالة طلبك، أرسل رقم الطلب وسنتحقق منه فوراً."
    if any(k in t for k in ["شكوى", "مشكلة", "اعتراض", "complaint", "issue"]):
        return "نعتذر عن أي إزعاج. اكتب تفاصيل شكواك ورقم التواصل وسيقوم فريق الدعم بمتابعتها."
    if any(k in t for k in ["ساعات", "دوام", "مواعيد", "hours", "open", "time"]):
        return "ساعات العمل: من السبت إلى الخميس، من 9:00 صباحاً حتى 9:00 مساءً."
    return f"وصلت رسالتك: {text}\nيمكنك السؤال عن: حالة الطلب، الشكاوى، أو ساعات العمل."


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
    if chat_id:
        reply = respond(text)
        send_telegram_reply(chat_id, reply)
    return jsonify({"ok": True})
