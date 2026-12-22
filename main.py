import os
import re
import requests
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

TOKEN = (os.environ.get("TOKEN") or os.environ.get("BOT_TOKEN") or "").strip()
TELEGRAM_API = f"https://api.telegram.org/bot{TOKEN}"

PENDING_ORDER = {}
ORDERS_DB = {
    "1001": "تمر سكري فاخر 2 كغ - قيد التجهيز",
    "1002": "تمر مجدول فاخر 3 كغ - تم الشحن، ويصل خلال يومين",
    "1003": "عجوة المدينة 1 كغ - تم التسليم",
}

HTML_PAGE = """
<!doctype html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>تمور القصيم</title>
  <style>
    :root {
      --bg: #f6efe2;
      --card: #fffdf8;
      --brown: #5e4326;
      --olive: #4c6438;
      --gold: #c49a45;
      --text: #2c241b;
      --muted: #6f6253;
      --border: #dfd1b8;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: "Segoe UI", Tahoma, Arial, sans-serif;
      background: var(--bg);
      color: var(--text);
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      align-items: center;
      padding: 36px 20px 90px;
    }
    .hero {
      width: 100%;
      max-width: 720px;
      text-align: center;
      margin-right: 120px;
    }
    .logo-ring {
      width: 190px;
      height: 190px;
      margin: 0 auto 18px;
      border-radius: 50%;
      border: 3px solid var(--gold);
      background: var(--card);
      display: grid;
      place-items: center;
      box-shadow: 0 10px 26px rgba(94, 67, 38, 0.12);
      overflow: hidden;
    }
    .logo-ring img {
      width: 100%;
      height: 100%;
      object-fit: cover;
    }
    h1 {
      margin: 0 0 6px;
      font-size: 38px;
      color: var(--brown);
      font-weight: 800;
    }
    .tagline {
      margin: 0 0 16px;
      color: var(--olive);
      font-size: 16px;
      font-weight: 600;
    }
    .desc {
      margin: 0 auto 28px;
      max-width: 560px;
      color: var(--muted);
      font-size: 14.5px;
      line-height: 1.8;
    }
    .dates-row {
      display: grid;
      grid-template-columns: repeat(4, minmax(110px, 1fr));
      gap: 10px;
      margin-top: 16px;
    }
    .date-pill {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 12px 8px;
      font-weight: 700;
      color: var(--brown);
      font-size: 14px;
    }

    /* نافذة الشات على اليمين */
    .chat-box {
      position: fixed;
      right: 22px;
      bottom: 22px;
      width: 340px;
      height: 490px;
      max-width: calc(100vw - 32px);
      max-height: calc(100vh - 40px);
      background: #fff;
      border: 1.5px solid var(--border);
      border-radius: 14px;
      box-shadow: 0 16px 36px rgba(44, 36, 27, 0.22);
      display: flex;
      flex-direction: column;
      overflow: hidden;
      z-index: 1000;
    }
    .chat-head {
      background: var(--brown);
      color: #fff;
      padding: 11px 14px;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    .chat-head strong { font-size: 14px; display: block; }
    .chat-head span { font-size: 11px; opacity: 0.9; }
    .close-btn {
      background: transparent;
      border: none;
      color: #fff;
      font-size: 18px;
      cursor: pointer;
    }
    .chat-msgs {
      flex: 1;
      padding: 12px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 8px;
      background: #faf7f2;
    }
    .bubble {
      max-width: 84%;
      padding: 8px 11px;
      border-radius: 11px;
      font-size: 13px;
      line-height: 1.5;
      white-space: pre-line;
    }
    .bubble.bot {
      align-self: flex-start;
      background: #fff;
      border: 1px solid var(--border);
      color: var(--text);
    }
    .bubble.user {
      align-self: flex-end;
      background: #d89b3c;
      color: #fff;
      font-weight: 600;
    }
    .quick-chips {
      display: flex;
      flex-wrap: wrap;
      gap: 5px;
      padding: 7px 10px;
      background: #fff;
      border-top: 1px solid var(--border);
    }
    .chip {
      border: 1px solid var(--border);
      background: #f8f3e8;
      color: var(--brown);
      border-radius: 999px;
      padding: 4px 9px;
      font-size: 11.5px;
      cursor: pointer;
    }
    .chat-form {
      display: flex;
      gap: 6px;
      padding: 8px 10px;
      background: #fff;
      border-top: 1px solid var(--border);
    }
    .chat-form input {
      flex: 1;
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 7px 10px;
      font-size: 13px;
      outline: none;
    }
    .chat-form button {
      background: var(--brown);
      color: #fff;
      border: none;
      border-radius: 8px;
      padding: 0 12px;
      font-weight: 700;
      cursor: pointer;
    }
    @media (max-width: 900px) {
      .hero { margin-right: 0; }
    }
  </style>
</head>
<body>
  <main class="hero">
    <div class="logo-ring">
      <img src="/static/logo.png" alt="شعار تمور القصيم" onerror="this.style.display='none'" />
    </div>
    <h1>تمور القصيم</h1>
    <p class="tagline">من النخلة إلى مائدتك... بطعم الأصالة</p>
    <p class="desc">
      التمر رفيق موائدنا منذ القدم، وزاد الصائم عند فطوره، وهدية الكرم في المجالس.
      نختار لكم أجود الأنواع من مزارع موثوقة ونحفظها بعناية لتصلكم طازجة.
    </p>
    <div class="dates-row">
      <div class="date-pill">عجوة</div>
      <div class="date-pill">مجدول</div>
      <div class="date-pill">برحي</div>
      <div class="date-pill">زهدي</div>
    </div>
  </main>

  <aside id="chatBox" class="chat-box">
    <div class="chat-head">
      <div>
        <strong>مساعد تمور القصيم</strong>
        <span>نرد عليك فوراً</span>
      </div>
      <button type="button" class="close-btn" onclick="document.getElementById('chatBox').style.display='none'">×</button>
    </div>
    <div id="chatMsgs" class="chat-msgs"></div>
    <div class="quick-chips">
      <button type="button" class="chip" data-q="حالة الطلب">حالة الطلب</button>
      <button type="button" class="chip" data-q="شكوى">شكوى</button>
      <button type="button" class="chip" data-q="ساعات العمل">ساعات العمل</button>
    </div>
    <form id="chatForm" class="chat-form">
      <input id="chatInput" type="text" placeholder="اكتب رسالتك..." autocomplete="off" />
      <button type="submit">إرسال</button>
    </form>
  </aside>

  <script>
    const msgs = document.getElementById("chatMsgs");
    const form = document.getElementById("chatForm");
    const input = document.getElementById("chatInput");
    const sessionId = "web_user";

    function addBubble(text, who) {
      const el = document.createElement("div");
      el.className = `bubble ${who}`;
      el.textContent = text;
      msgs.appendChild(el);
      msgs.scrollTop = msgs.scrollHeight;
    }

    async function sendText(text) {
      const q = (text || "").trim();
      if (!q) return;
      addBubble(q, "user");
      try {
        const res = await fetch("/webchat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ session_id: sessionId, message: q })
        });
        const data = await res.json();
        addBubble(data.reply || "تم الاستلام.", "bot");
      } catch {
        addBubble("تعذر الاتصال بالخادم.", "bot");
      }
    }

    form.addEventListener("submit", (e) => {
      e.preventDefault();
      const v = input.value;
      input.value = "";
      sendText(v);
    });

    document.querySelectorAll(".chip").forEach((b) => {
      b.addEventListener("click", () => sendText(b.dataset.q));
    });

    addBubble("أهلاً بك في مساعد تمور القصيم! كيف يمكنني مساعدتك؟", "bot");
  </script>
</body>
</html>
"""


def respond(key, text: str) -> str:
    raw = (text or "").strip()
    t = raw.lower()

    if not t or t in {"/start", "start", "مرحبا", "اهلا", "أهلا"}:
        PENDING_ORDER.pop(key, None)
        return "أهلاً بك في مساعد تمور القصيم! اسألني عن: حالة الطلب، شكوى، أو ساعات العمل."

    if PENDING_ORDER.get(key) and re.fullmatch(r"\d{3,10}", raw):
        PENDING_ORDER.pop(key, None)
        info = ORDERS_DB.get(raw, "قيد المراجعة لدى قسم الشحن")
        return f"حالة الطلب #{raw}:\n{info}"

    if any(k in t for k in ["طلب", "حالة", "شحن", "توصيل", "order"]):
        PENDING_ORDER[key] = True
        return "لمعرفة حالة طلبك، أرسل رقم الطلب (مثال: 1002)."

    if any(k in t for k in ["شكوى", "مشكلة", "اعتراض", "complaint"]):
        PENDING_ORDER.pop(key, None)
        return "نعتذر عن أي إزعاج. اكتب تفاصيل شكواك وسيتواصل معك فريق الدعم."

    if any(k in t for k in ["ساعات", "دوام", "مواعيد", "hours"]):
        PENDING_ORDER.pop(key, None)
        return "ساعات العمل: السبت إلى الخميس من 9:00 صباحاً إلى 9:00 مساءً (الجمعة: 6:00 إلى 8:00 مساءً)."

    return f"وصلت رسالتك: {raw}\nيمكنك السؤال عن: حالة الطلب، شكوى، أو ساعات العمل."


def send_telegram_reply(chat_id, text: str):
    if not TOKEN or not chat_id:
        return
    requests.post(
        f"{TELEGRAM_API}/sendMessage",
        json={"chat_id": chat_id, "text": text},
        timeout=15,
    )


@app.get("/")
def home():
    return render_template_string(HTML_PAGE), 200


@app.post("/webchat")
def webchat():
    data = request.get_json(silent=True) or {}
    sid = str(data.get("session_id") or "web_user")
    msg = data.get("message") or ""
    return jsonify({"reply": respond(f"web:{sid}", msg)})


@app.post("/webhook")
def webhook():
    update = request.get_json(silent=True) or {}
    message = update.get("message") or update.get("edited_message") or {}
    chat_id = (message.get("chat") or {}).get("id")
    text = message.get("text") or ""
    if chat_id:
        reply = respond(f"tg:{chat_id}", text)
        send_telegram_reply(chat_id, reply)
    return jsonify({"ok": True})
