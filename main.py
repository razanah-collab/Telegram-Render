import os
import requests
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

TOKEN = (os.environ.get("TOKEN") or os.environ.get("BOT_TOKEN") or "").strip()
TELEGRAM_API = f"https://api.telegram.org/bot{TOKEN}"

HTML_PAGE = """
<!doctype html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>بوت خدمة العملاء</title>
  <style>
    :root {
      --bg: #f6f2eb;
      --card: #ffffff;
      --accent: #6b4423;
      --accent-soft: #efe6d8;
      --text: #231f20;
      --muted: #6c655f;
      --border: #e3d9c8;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: system-ui, -apple-system, "Segoe UI", Tahoma, sans-serif;
      background: var(--bg);
      color: var(--text);
      min-height: 100vh;
      display: grid;
      place-items: center;
      padding: 24px;
    }
    .card {
      width: 100%;
      max-width: 560px;
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 18px;
      padding: 28px;
      box-shadow: 0 12px 30px rgba(35, 31, 32, 0.06);
    }
    .badge {
      display: inline-block;
      background: var(--accent-soft);
      color: var(--accent);
      font-weight: 600;
      font-size: 13px;
      padding: 6px 12px;
      border-radius: 999px;
      margin-bottom: 14px;
    }
    h1 {
      margin: 0 0 8px;
      font-size: 24px;
      color: var(--accent);
    }
    p {
      margin: 0 0 18px;
      color: var(--muted);
      line-height: 1.7;
    }
    .chips {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 18px;
    }
    .chip {
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 7px 14px;
      font-size: 14px;
    }
    .status {
      font-size: 13px;
      color: #1f6f43;
      background: #eaf7ef;
      border: 1px solid #bfe6cf;
      padding: 10px 14px;
      border-radius: 12px;
    }
  </style>
</head>
<body>
  <div class="card">
    <div class="badge">Telegram Webhook Active</div>
    <h1>مساعد خدمة العملاء</h1>
    <p>واجهة ويب تعريفية متصلة بالبوت على تليجرام لاستقبال رسائل الـ Webhook والرد التلقائي.</p>
    <div class="chips">
      <span class="chip">/start</span>
      <span class="chip">حالة الطلب</span>
      <span class="chip">الشكاوى</span>
      <span class="chip">ساعات العمل</span>
    </div>
    <div class="status">الحالة: يعمل عبر Render على المسار <code>/webhook</code></div>
  </div>
</body>
</html>
"""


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
    return render_template_string(HTML_PAGE), 200


@app.post("/webhook")
def webhook():
    update = request.get_json(silent=True) or {}
    chat_id, text = extract_message(update)
    if chat_id:
        reply = respond(text)
        send_telegram_reply(chat_id, reply)
    return jsonify({"ok": True})
