import os
import re
import requests
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

TOKEN = (os.environ.get("TOKEN") or os.environ.get("BOT_TOKEN") or "").strip()
TELEGRAM_API = f"https://api.telegram.org/bot{TOKEN}"

# ذاكرة بسيطة حسب chat_id لتتبع من ينتظر إدخال رقم الطلب
PENDING_ORDER = {}

# غيّري اسم الملف حسب اللوجو اللي بترفعيه (مثلاً /static/logo.png أو /static/logo.svg)
LOGO_URL = "/static/logo.png"

HTML_PAGE = """
<!doctype html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>بوت خدمة العملاء</title>
  <style>
    :root {
      --bg: #f4f1ea;
      --surface: #ffffff;
      --ink: #1e1b18;
      --accent: #5c3d24;
      --accent-2: #8a5a32;
      --border: #d8ccb8;
      --bot-bubble: #f2ece2;
      --user-bubble: #5c3d24;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: "Segoe UI", Tahoma, Arial, sans-serif;
      background: var(--bg);
      color: var(--ink);
      min-height: 100vh;
    }
    .chat-widget {
      position: fixed;
      right: 24px;
      bottom: 24px;
      width: 390px;
      max-width: calc(100vw - 32px);
      height: 560px;
      max-height: calc(100vh - 48px);
      background: var(--surface);
      border: 2px solid var(--accent);
      border-radius: 18px;
      box-shadow: 0 18px 42px rgba(30, 27, 24, 0.22);
      display: flex;
      flex-direction: column;
      overflow: hidden;
      z-index: 1000;
    }
    .chat-header {
      background: linear-gradient(135deg, var(--accent), var(--accent-2));
      color: #fff;
      padding: 12px 14px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 10px;
    }
    .brand img {
      width: 36px;
      height: 36px;
      border-radius: 10px;
      object-fit: cover;
      background: #fff;
      padding: 2px;
    }
    .chat-title { font-weight: 700; font-size: 15px; line-height: 1.2; }
    .chat-sub { font-size: 11px; opacity: 0.92; }
    .chat-body {
      flex: 1;
      padding: 14px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 10px;
      background: #fcfaf7;
    }
    .msg {
      max-width: 84%;
      padding: 10px 12px;
      border-radius: 14px;
      font-size: 13.5px;
      line-height: 1.55;
      white-space: pre-line;
      border: 1px solid transparent;
    }
    .msg.bot {
      align-self: flex-start;
      background: var(--bot-bubble);
      color: var(--ink);
      border-color: var(--border);
      border-bottom-right-radius: 4px;
    }
    .msg.user {
      align-self: flex-end;
      background: var(--user-bubble);
      color: #fff;
      border-bottom-left-radius: 4px;
    }
    .quick-bar {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      padding: 8px 12px;
      background: var(--surface);
      border-top: 1px solid var(--border);
    }
    .quick-btn {
      background: #f5efe6;
      color: var(--accent);
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 5px 10px;
      font-size: 12px;
      cursor: pointer;
      font-weight: 600;
    }
    .chat-footer {
      display: flex;
      gap: 8px;
      padding: 10px 12px;
      background: var(--surface);
      border-top: 1px solid var(--border);
    }
    .chat-footer input {
      flex: 1;
      border: 1.5px solid var(--border);
      border-radius: 12px;
      padding: 9px 12px;
      font-size: 13.5px;
      outline: none;
    }
    .chat-footer button {
      background: var(--accent);
      color: #fff;
      border: none;
      border-radius: 12px;
      padding: 0 16px;
      font-weight: 700;
      cursor: pointer;
    }
  </style>
</head>
<body>
  <aside class="chat-widget" aria-label="نافذة البوت">
    <div class="chat-header">
      <div class="brand">
        <img src="{{ logo_url }}" alt="Logo" onerror="this.style.display='none'" />
        <div>
          <div class="chat-title">بوت خدمة العملاء</div>
          <div class="chat-sub">@renderhelp9482bot</div>
        </div>
      </div>
      <span class="chat-sub">متصل</span>
    </div>

    <div id="chatBody" class="chat-body"></div>

    <div class="quick-bar">
      <button type="button" class="quick-btn" data-q="/start">/start</button>
      <button type="button" class="quick-btn" data-q="حالة الطلب">حالة الطلب</button>
      <button type="button" class="quick-btn" data-q="الشكاوى">الشكاوى</button>
      <button type="button" class="quick-btn" data-q="ساعات العمل">ساعات العمل</button>
    </div>

    <form id="chatForm" class="chat-footer">
      <input id="msgInput" type="text" placeholder="اكتب رسالتك هنا..." autocomplete="off" />
      <button type="submit">إرسال</button>
    </form>
  </aside>

  <script>
    const chatBody = document.getElementById("chatBody");
    const chatForm = document.getElementById("chatForm");
    const msgInput = document.getElementById("msgInput");
    const chatId = 999001;

    function appendMsg(text, sender) {
      const div = document.createElement("div");
      div.className = `msg ${sender}`;
      div.textContent = text;
      chatBody.appendChild(div);
      chatBody.scrollTop = chatBody.scrollHeight;
    }

    async function sendMessage(text) {
      const clean = (text || "").trim();
      if (!clean) return;
      appendMsg(clean, "user");

      try {
        const res = await fetch("/webhook", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            message: { chat: { id: chatId }, text: clean }
          })
        });
        const data = await res.json();
        appendMsg(data.reply || "تم الاستلام.", "bot");
      } catch (e) {
        appendMsg("تعذر الاتصال بالخادم.", "bot");
      }
    }

    chatForm.addEventListener("submit", (e) => {
      e.preventDefault();
      const text = msgInput.value;
      msgInput.value = "";
      sendMessage(text);
    });

    document.querySelectorAll(".quick-btn").forEach((btn) => {
      btn.addEventListener("click", () => sendMessage(btn.dataset.q));
    });

    appendMsg(
      "أهلاً بك في خدمة العملاء! كيف يمكنني مساعدتك؟\\n• حالة الطلب\\n• الشكاوى\\n• ساعات العمل",
      "bot"
    );
  </script>
</body>
</html>
"""


def extract_message(update: dict):
    message = update.get("message") or update.get("edited_message") or {}
    chat = message.get("chat") or {}
    chat_id = chat.get("id")
    text = message.get("text") or ""
    return chat_id, text


def respond(chat_id, text: str) -> str:
    raw = (text or "").strip()
    t = raw.lower()

    if not t or t in {"/start", "start", "hi", "hello", "مرحبا", "اهلا", "أهلا"}:
        PENDING_ORDER.pop(chat_id, None)
        return (
            "أهلاً بك في خدمة العملاء! كيف يمكنني مساعدتك؟\n"
            "• حالة الطلب\n"
            "• الشكاوى\n"
            "• ساعات العمل"
        )

    if any(k in t for k in ["طلب", "حالة", "شحن", "توصيل", "order", "status", "track"]):
        PENDING_ORDER[chat_id] = True
        return "لمعرفة حالة طلبك، أرسل رقم الطلب وسنتحقق منه فوراً."

    if PENDING_ORDER.get(chat_id) and re.fullmatch(r"[A-Za-z0-9_-]{2,20}", raw):
        PENDING_ORDER.pop(chat_id, None)
        return f"تم التحقق من الطلب رقم {raw}: الطلب قيد التجهيز وسيتم إشعارك عند الشحن."

    if any(k in t for k in ["شكوى", "مشكلة", "اعتراض", "complaint", "issue"]):
        PENDING_ORDER.pop(chat_id, None)
        return "نعتذر عن أي إزعاج. اكتب تفاصيل شكواك ورقم التواصل وسيقوم فريق الدعم بمتابعتها."

    if any(k in t for k in ["ساعات", "دوام", "مواعيد", "hours", "open", "time"]):
        PENDING_ORDER.pop(chat_id, None)
        return "ساعات العمل: من السبت إلى الخميس، من 9:00 صباحاً حتى 9:00 مساءً."

    return f"وصلت رسالتك: {raw}\nيمكنك السؤال عن: حالة الطلب، الشكاوى، أو ساعات العمل."


def send_telegram_reply(chat_id, text: str):
    if not TOKEN or not chat_id or chat_id == 999001:
        return
    requests.post(
        f"{TELEGRAM_API}/sendMessage",
        json={"chat_id": chat_id, "text": text},
        timeout=15,
    )


@app.get("/")
def home():
    return render_template_string(HTML_PAGE, logo_url=LOGO_URL), 200


@app.post("/webhook")
def webhook():
    update = request.get_json(silent=True) or {}
    chat_id, text = extract_message(update)
    reply = respond(chat_id, text) if chat_id else ""
    if chat_id:
        send_telegram_reply(chat_id, reply)
    return jsonify({"ok": True, "reply": reply})
