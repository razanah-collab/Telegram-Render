import os
from fastapi import FastAPI, Request
import requests

app = FastAPI()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
TELEGRAM_API = f"https://api.telegram.org/bot{BOT_TOKEN}"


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
    return "تم استلام رسالتك. يمكنك السؤال عن: حالة الطلب، الشكاوى، أو ساعات العمل."


def send_message(chat_id: int, text: str) -> None:
    if not BOT_TOKEN:
        return
    requests.post(
        f"{TELEGRAM_API}/sendMessage",
        json={"chat_id": chat_id, "text": text},
        timeout=10,
    )


@app.get("/")
def health():
    return {"status": "ok", "service": "Telegram-Render"}


@app.post("/webhook")
async def telegram_webhook(request: Request):
    update = await request.json()
    message = update.get("message") or update.get("edited_message")
    if not message:
        return {"ok": True}

    chat_id = message["chat"]["id"]
    text = message.get("text", "")
    reply = respond(text)
    send_message(chat_id, reply)
    return {"ok": True}