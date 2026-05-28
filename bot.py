import telebot
import json
import requests
import websocket
import threading
import time
import random
import html
import re
import os
import signal
from collections import defaultdict

# ============================================================
# PATCH لـ AppHost - يمنع الإنهاء المفاجئ
# ============================================================
os.environ["WORKER_TIMEOUT"] = "300"
signal.signal(signal.SIGTERM, lambda *args: None)

# ============================================================
# 「 Cheat 」RISKY - THE LEGENDARY BOT
# ============================================================

TOKEN = "8899389180:AAFBQ-X6gSadW33zNhhnFFFxDK_4beciB-I"
bot = telebot.TeleBot(TOKEN, parse_mode="HTML")

# ============================================================
# EMOJIS
# ============================================================
EMOJI_WELCOME = "5017073954133640188"
EMOJI_USER = "5017154574964753399"
EMOJI_ID = "5017497085721708142"
EMOJI_LOADING = "5017558392084890552"
EMOJI_SUCCESS = "5019348457144452062"
EMOJI_WAIT = "5017351305941746807"
EMOJI_MODEL = "5019373307825226748"
EMOJI_SETTINGS = "6284823449508520042"
EMOJI_DEV = "6285276864910989968"
EMOJI_STATS = "6285325922027444862"
EMOJI_BACK = "6282623408345720092"
EMOJI_POWER = "6285244772915354790"
EMOJI_OFF = "6285212380272009405"
EMOJI_PANEL = "6284869809385511945"
EMOJI_LINK = "6285317336387820200"
EMOJI_INFO = "6285022315084258332"
EMOJI_WORM = "6285276864910989968"
EMOJI_LEGAL = "6284823449508520042"
EMOJI_FUSION = "5019348457144452062"
EMOJI_BEAST = "6285244772915354790"

DEV_URL = "https://t.me/RiskyCheat"
DEV_CH_URL = "https://t.me/RiskyCheat"

# ============================================================
# 12 MODEL
# ============================================================
MODELS = {
    "1": {"id": "chat_gpt", "name": "ChatGPT"},
    "2": {"id": "gemini", "name": "Gemini"},
    "3": {"id": "claude", "name": "Claude"},
    "4": {"id": "grok_ai", "name": "Grok AI"},
    "5": {"id": "deepseek", "name": "DeepSeek"},
    "6": {"id": "qwen", "name": "Qwen"},
    "7": {"id": "mistral_ai", "name": "Mistral AI"},
    "8": {"id": "llama", "name": "Llama"},
    "9": {"id": "ai21", "name": "AI21"},
    "10": {"id": "amazon_nova", "name": "Amazon Nova"},
    "11": {"id": "moonshot", "name": "Moonshot"},
    "12": {"id": "glm", "name": "GLM"}
}

# ============================================================
# CONFIG
# ============================================================
STREAM_UPDATE_SECONDS = 0.8
MAIN_STATUS_SECONDS = 0.8
REQUEST_TIMEOUT = 25
WAIT_TIMEOUT = 90
TG_LIMIT = 3900
MAX_RETRIES = 3

# ============================================================
# USER DATA
# ============================================================
user_data = defaultdict(lambda: {
    "models": {
        m["id"]: {
            "name": m["name"],
            "enabled": True,
            "fails": 0,
            "auto_disabled": False,
            "responses": ""
        } for m in MODELS.values()
    },
    "is_processing": False,
    "current_mode": "worm",
    "total_requests": 0,
    "total_finished": 0,
    "total_errors": 0,
    "context_history": [],
    "joined_at": int(time.time())
})

user_locks = defaultdict(threading.Lock)

# ============================================================
# UTILS
# ============================================================
def esc(x):
    return html.escape(str(x or ""))

def tg_emoji(eid):
    return "<tg-emoji emoji-id=\"" + eid + "\"></tg-emoji>"

def progress_bar(percent, size=12):
    filled = int(size * percent / 100)
    return "▰" * filled + "▱" * (size - filled)

def safe_edit(chat_id, msg_id, text, reply_markup=None):
    try:
        bot.edit_message_text(
            text=text,
            chat_id=chat_id,
            message_id=msg_id,
            reply_markup=reply_markup,
            disable_web_page_preview=True
        )
    except:
        pass

def split_plain_text(text, limit=TG_LIMIT):
    chunks = []
    current = ""
    for line in text.split("\n"):
        if len(current) + len(line) + 1 <= limit:
            current += line + "\n"
        else:
            if current.strip():
                chunks.append(current.rstrip())
            if len(line) <= limit:
                current = line + "\n"
            else:
                for i in range(0, len(line), limit):
                    chunks.append(line[i:i+limit])
                current = ""
    if current.strip():
        chunks.append(current.rstrip())
    return chunks if chunks else [""]

def split_html_safely(text, limit=TG_LIMIT):
    blocks = re.split(r"(<pre>.*?</pre>|<blockquote expandable>.*?</blockquote>|<blockquote>.*?</blockquote>)", text, flags=re.S)
    chunks = []
    current = ""
    for block in blocks:
        if not block:
            continue
        if len(current) + len(block) <= limit:
            current += block
        else:
            if current:
                chunks.append(current)
                current = ""
            if len(block) <= limit:
                current = block
            else:
                pcs = split_plain_text(block, limit)
                chunks.extend(pcs[:-1])
                current = pcs[-1]
    if current:
        chunks.append(current)
    return chunks if chunks else [""]

def send_split_message(chat_id, text, reply_markup=None):
    chunks = split_html_safely(text)
    first = None
    for i, chunk in enumerate(chunks):
        msg = bot.send_message(
            chat_id,
            chunk,
            reply_markup=reply_markup if i == 0 else None,
            disable_web_page_preview=True
        )
        if first is None:
            first = msg
    return first

def md_to_html(text):
    if not text:
        return "لا يوجد رد."

    code_blocks = []
    inline_codes = []

    def keep_block(m):
        code_blocks.append(m.group(1))
        return "@@CODEBLOCK_" + str(len(code_blocks)-1) + "@@"

    def keep_inline(m):
        inline_codes.append(m.group(1))
        return "@@INLINECODE_" + str(len(inline_codes)-1) + "@@"

    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"```(?:\w+)?\n?(.*?)```", keep_block, text, flags=re.S)
    text = re.sub(r"`([^`\n]+)`", keep_inline, text)

    text = html.escape(text)

    text = re.sub(r"\[(.*?)\]\((https?://[^\s)]+)\)", r'<a href="\2">\1</a>', text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text, flags=re.S)
    text = re.sub(r"__(.+?)__", r"<b>\1</b>", text, flags=re.S)
    text = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<i>\1</i>", text, flags=re.S)
    text = re.sub(r"(?<!_)_(?!_)(.+?)(?<!_)_(?!_)", r"<i>\1</i>", text, flags=re.S)
    text = re.sub(r"~~(.+?)~~", r"<s>\1</s>", text, flags=re.S)

    for i, block in enumerate(code_blocks):
        placeholder = "@@CODEBLOCK_" + str(i) + "@@"
        text = text.replace(placeholder, "<pre>" + html.escape(block.strip()) + "</pre>")

    for i, code in enumerate(inline_codes):
        placeholder = "@@INLINECODE_" + str(i) + "@@"
        text = text.replace(placeholder, "<code>" + html.escape(code) + "</code>")

    return text

# ============================================================
# KEYBOARDS
# ============================================================
def build_main_kb(uid):
    mode = user_data[uid]["current_mode"]
    
    keyboard = [
        [
            {
                "text": "WORM MODE" if mode == "worm" else "WORM",
                "callback_data": "mode_worm",
                "style": "success" if mode == "worm" else "primary",
                "icon_custom_emoji_id": EMOJI_WORM
            },
            {
                "text": "LEGAL MODE" if mode == "legal" else "LEGAL",
                "callback_data": "mode_legal",
                "style": "success" if mode == "legal" else "primary",
                "icon_custom_emoji_id": EMOJI_LEGAL
            }
        ],
        [
            {
                "text": "إعدادات النماذج",
                "callback_data": "open_settings",
                "style": "primary",
                "icon_custom_emoji_id": EMOJI_SETTINGS
            },
            {
                "text": "إحصائياتي",
                "callback_data": "my_stats",
                "style": "success",
                "icon_custom_emoji_id": EMOJI_STATS
            }
        ],
        [
            {
                "text": "المطور",
                "url": DEV_URL,
                "style": "danger",
                "icon_custom_emoji_id": EMOJI_DEV
            },
            {
                "text": "القناة",
                "url": DEV_CH_URL,
                "style": "primary",
                "icon_custom_emoji_id": EMOJI_LINK
            }
        ]
    ]
    return json.dumps({"inline_keyboard": keyboard})

def build_settings_kb(uid):
    keyboard = []
    row = []

    for m in MODELS.values():
        mid = m["id"]
        md = user_data[uid]["models"][mid]
        status = "ON" if md["enabled"] else "OFF"
        extra = ""
        if md["auto_disabled"]:
            extra = " - AUTO"
        row.append({
            "text": status + " " + md["name"] + extra,
            "callback_data": "tgl::" + mid,
            "style": "success" if md["enabled"] else "danger",
            "icon_custom_emoji_id": EMOJI_POWER if md["enabled"] else EMOJI_OFF
        })
        if len(row) == 2:
            keyboard.append(row)
            row = []

    if row:
        keyboard.append(row)

    keyboard.append([
        {
            "text": "تفعيل الكل",
            "callback_data": "all_on",
            "style": "success",
            "icon_custom_emoji_id": EMOJI_SUCCESS
        },
        {
            "text": "إيقاف الكل",
            "callback_data": "all_off",
            "style": "danger",
            "icon_custom_emoji_id": EMOJI_WAIT
        }
    ])

    keyboard.append([
        {
            "text": "رجوع",
            "callback_data": "back_home",
            "style": "primary",
            "icon_custom_emoji_id": EMOJI_BACK
        }
    ])

    return json.dumps({"inline_keyboard": keyboard})

def get_enabled_models(uid):
    return [m["id"] for m in MODELS.values() if user_data[uid]["models"][m["id"]]["enabled"]]

# ============================================================
# TEXTS
# ============================================================
def home_text(message):
    uid = message.chat.id
    name = esc(message.from_user.first_name)
    mode = user_data[uid]["current_mode"]
    mode_name = "WORM" if mode == "worm" else "LEGAL"
    mode_desc = "بلا قيود - كل النماذج - دقة 100%" if mode == "worm" else "رد واحد قوي - موثوق - قانوني"
    
    lines = []
    lines.append("<b>" + tg_emoji(EMOJI_WELCOME) + " Cheat RISKY</b>")
    lines.append("——————————————————————————————")
    lines.append("<blockquote>" + tg_emoji(EMOJI_USER) + " المستخدم: <b>" + name + "</b></blockquote>")
    lines.append("<blockquote>" + tg_emoji(EMOJI_ID) + " المعرف: <code>" + str(uid) + "</code></blockquote>")
    lines.append("<blockquote>" + tg_emoji(EMOJI_PANEL) + " الوضع: <b>" + mode_name + "</b>\n" + tg_emoji(EMOJI_INFO) + " " + mode_desc + "</blockquote>")
    lines.append("<blockquote expandable>" + tg_emoji(EMOJI_BEAST) + " 12 نموذج ذكاء اصطناعي - رد واحد أسطوري - ذاكرة لا تنسى</blockquote>")
    lines.append("<a href='" + DEV_URL + "'>المطور</a> - <a href='" + DEV_CH_URL + "'>القناة</a>")
    
    return "\n".join(lines)

def settings_text(uid):
    enabled = sum(1 for v in user_data[uid]["models"].values() if v["enabled"])
    auto_off = sum(1 for v in user_data[uid]["models"].values() if v["auto_disabled"])
    
    lines = []
    lines.append("<b>" + tg_emoji(EMOJI_SETTINGS) + " إعدادات النماذج</b>")
    lines.append("——————————————————————————————")
    lines.append("<blockquote>" + tg_emoji(EMOJI_SUCCESS) + " المفعلة: <b>" + str(enabled) + "/12</b></blockquote>")
    lines.append("<blockquote>" + tg_emoji(EMOJI_WAIT) + " المعطلة: <b>" + str(12 - enabled) + "</b></blockquote>")
    lines.append("<blockquote expandable>" + tg_emoji(EMOJI_INFO) + " في WORM MODE: التعطيل التلقائي معطل، كل النماذج تعمل دائما.</blockquote>")
    
    return "\n".join(lines)

def stats_text(uid):
    d = user_data[uid]
    enabled = sum(1 for v in d["models"].values() if v["enabled"])
    mode = "WORM" if d["current_mode"] == "worm" else "LEGAL"
    
    lines = []
    lines.append("<b>" + tg_emoji(EMOJI_STATS) + " إحصائيات Cheat RISKY</b>")
    lines.append("——————————————————————————————")
    lines.append("<blockquote>" + tg_emoji(EMOJI_PANEL) + " الوضع الحالي: <b>" + mode + "</b></blockquote>")
    lines.append("<blockquote>" + tg_emoji(EMOJI_INFO) + " الطلبات: <b>" + str(d["total_requests"]) + "</b></blockquote>")
    lines.append("<blockquote>" + tg_emoji(EMOJI_SUCCESS) + " المكتملة: <b>" + str(d["total_finished"]) + "</b></blockquote>")
    lines.append("<blockquote>" + tg_emoji(EMOJI_WAIT) + " الأخطاء: <b>" + str(d["total_errors"]) + "</b></blockquote>")
    lines.append("<blockquote>" + tg_emoji(EMOJI_MODEL) + " النماذج المفعلة: <b>" + str(enabled) + "/12</b></blockquote>")
    
    return "\n".join(lines)

# ============================================================
# FUSION ENGINE
# ============================================================
def fusion_responses(uid, responses_dict):
    if not responses_dict or len(responses_dict) == 0:
        return None
    
    if len(responses_dict) == 1:
        return list(responses_dict.values())[0]
    
    fusion_text = "تم دمج الردود من عدة نماذج:\n\n"
    
    for name, text in responses_dict.items():
        if text and len(text) > 50:
            fusion_text += "◆ " + text.strip() + "\n\n"
    
    return fusion_text.strip()

# ============================================================
# FALLBACK
# ============================================================
def get_fallback_model(failed_model):
    fallbacks = {
        "chat_gpt": "gemini",
        "gemini": "claude",
        "claude": "deepseek",
        "deepseek": "qwen",
        "grok_ai": "mistral_ai",
        "qwen": "llama",
        "mistral_ai": "ai21",
        "llama": "amazon_nova",
        "ai21": "moonshot",
        "amazon_nova": "glm",
        "moonshot": "chat_gpt",
        "glm": "gemini"
    }
    return fallbacks.get(failed_model)

def touch_success(uid, model_key):
    user_data[uid]["models"][model_key]["fails"] = 0
    user_data[uid]["models"][model_key]["auto_disabled"] = False

def touch_fail(uid, model_key):
    md = user_data[uid]["models"][model_key]
    if user_data[uid]["current_mode"] == "worm":
        md["fails"] += 1
        return
    md["fails"] += 1
    if md["fails"] >= 3:
        md["enabled"] = False
        md["auto_disabled"] = True

# ============================================================
# STATUS MESSAGES
# ============================================================
def status_message(uid, tracker):
    total = len(tracker)
    done_count = sum(1 for v in tracker.values() if v in ("done", "error"))
    percent = int((done_count / total) * 100) if total else 100
    mode = "WORM" if user_data[uid]["current_mode"] == "worm" else "LEGAL"

    lines = []
    lines.append("<b>" + tg_emoji(EMOJI_LOADING) + " Cheat RISKY - " + mode + "</b>")
    lines.append("——————————————————————————————")

    for mid, state in tracker.items():
        name = user_data[uid]["models"][mid]["name"]
        if state == "done":
            eid = EMOJI_SUCCESS
        elif state == "error":
            eid = EMOJI_WAIT
        else:
            eid = EMOJI_LOADING
        lines.append("<blockquote>" + tg_emoji(eid) + " <b>" + esc(name) + "</b></blockquote>")

    bar = progress_bar(percent)
    lines.append("<blockquote expandable>" + bar + " <b>" + str(percent) + "%</b></blockquote>")
    
    return "\n".join(lines)

def model_wait_box(name):
    lines = []
    lines.append("<b>" + tg_emoji(EMOJI_MODEL) + " " + esc(name) + "</b>")
    lines.append("<blockquote>" + tg_emoji(EMOJI_LOADING) + " جاري الاتصال...</blockquote>")
    lines.append("<blockquote expandable>" + tg_emoji(EMOJI_INFO) + " بانتظار الرد...</blockquote>")
    return "\n".join(lines)

def model_live_box(name, body_html):
    lines = []
    lines.append("<b>" + tg_emoji(EMOJI_MODEL) + " " + esc(name) + "</b>")
    lines.append("<blockquote>" + tg_emoji(EMOJI_LOADING) + " بث مباشر...</blockquote>")
    lines.append("<blockquote expandable>" + body_html + "</blockquote>")
    return "\n".join(lines)

def model_final_box(name, body_html):
    lines = []
    lines.append("<b>" + tg_emoji(EMOJI_MODEL) + " " + esc(name) + "</b>")
    lines.append("<blockquote>" + tg_emoji(EMOJI_SUCCESS) + " الرد النهائي</blockquote>")
    lines.append("<blockquote expandable>" + body_html + "</blockquote>")
    return "\n".join(lines)

def model_error_box(name, auto_disabled=False):
    note = ""
    if auto_disabled:
        note = "\n<blockquote>" + tg_emoji(EMOJI_OFF) + " تم تعطيل النموذج تلقائيا</blockquote>"
    else:
        note = "\n<blockquote>" + tg_emoji(EMOJI_LOADING) + " جاري إعادة المحاولة...</blockquote>"
    
    lines = []
    lines.append("<b>" + tg_emoji(EMOJI_MODEL) + " " + esc(name) + "</b>")
    lines.append("<blockquote>" + tg_emoji(EMOJI_WAIT) + " تعذر الرد</blockquote>")
    lines.append(note)
    return "\n".join(lines)

# ============================================================
# CORE - محرك الاتصال
# ============================================================
def get_ai_response_stream(model_id, user_text, chat_id, msg_id, tracker, model_key, attempt=0):
    full_text = ""
    done_event = threading.Event()
    last_edit = 0

    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Origin": "https://eye2.ai",
            "Referer": "https://eye2.ai/",
            "Content-Type": "application/json",
            "X-Forwarded-For": str(random.randint(1,255)) + "." + str(random.randint(0,255)) + "." + str(random.randint(0,255)) + "." + str(random.randint(0,255))
        }

        r = requests.post(
            "https://api.eye2.ai/api/v1/conversation/share-id",
            headers=headers,
            json={"text": user_text},
            timeout=REQUEST_TIMEOUT
        )
        share_id = r.json().get("share_id")
        if not share_id:
            raise Exception("No Share ID")

        def on_open(ws):
            ws.send("40" + json.dumps({"shareId": share_id}))
            time.sleep(0.3)
            ws.send("42" + json.dumps(["llm:conversation:request", {"shareId": share_id, "llmList": [model_id]}]))

        def on_message(ws, msg):
            nonlocal full_text, last_edit
            try:
                if msg == "2":
                    ws.send("3")
                    return

                if msg.startswith("42"):
                    payload = json.loads(msg[2:])
                    if not isinstance(payload, list) or len(payload) < 2:
                        return

                    event_name = payload[0]
                    body = payload[1]

                    if event_name == "llm:conversation:end":
                        done_event.set()
                        return

                    if isinstance(body, dict) and body.get("llm") == model_id:
                        d = body.get("data", {})
                        txt = ""
                        if isinstance(d, dict):
                            txt = d.get("data", "") or d.get("text", "") or d.get("message", "")
                        elif isinstance(d, str):
                            txt = d

                        if txt:
                            full_text = str(txt)
                            now = time.time()
                            if now - last_edit >= STREAM_UPDATE_SECONDS:
                                name = user_data[chat_id]["models"][model_key]["name"]
                                preview = md_to_html(full_text[:2500])
                                safe_edit(chat_id, msg_id, model_live_box(name, preview))
                                last_edit = now
            except:
                pass

        def on_error(ws, error):
            done_event.set()

        def on_close(ws, code, reason):
            done_event.set()

        ws = websocket.WebSocketApp(
            "wss://api.eye2.ai/socket.io/?EIO=4&transport=websocket",
            header=headers,
            on_open=on_open,
            on_message=on_message,
            on_error=on_error,
            on_close=on_close
        )

        threading.Thread(target=ws.run_forever, daemon=True).start()
        done_event.wait(WAIT_TIMEOUT)
        try:
            ws.close()
        except:
            pass

        if not full_text.strip():
            raise Exception("Empty response")

        tracker[model_key] = "done"
        touch_success(chat_id, model_key)
        user_data[chat_id]["total_finished"] += 1
        
        name = user_data[chat_id]["models"][model_key]["name"]
        user_data[chat_id]["models"][model_key]["responses"] = full_text

        name = user_data[chat_id]["models"][model_key]["name"]
        final_html = md_to_html(full_text)
        chunks = split_html_safely(model_final_box(name, final_html))

        if chunks:
            safe_edit(chat_id, msg_id, chunks[0])
            for extra in chunks[1:]:
                bot.send_message(chat_id, extra, disable_web_page_preview=True)

    except Exception as e:
        if attempt < MAX_RETRIES:
            time.sleep(1.5)
            get_ai_response_stream(model_id, user_text, chat_id, msg_id, tracker, model_key, attempt + 1)
        else:
            # جرب نموذج بديل
            fallback_model = get_fallback_model(model_id)
            if fallback_model and fallback_model != model_id:
                get_ai_response_stream(fallback_model, user_text, chat_id, msg_id, tracker, model_key, 0)
            else:
                tracker[model_key] = "error"
                touch_fail(chat_id, model_key)
                user_data[chat_id]["total_errors"] += 1
                name = user_data[chat_id]["models"][model_key]["name"]
                safe_edit(chat_id, msg_id, model_error_box(name, user_data[chat_id]["models"][model_key]["auto_disabled"]))

# ============================================================
# MONITOR
# ============================================================
def monitor_live_status(uid, main_msg_id, tracker):
    while True:
        safe_edit(uid, main_msg_id, status_message(uid, tracker))
        if all(v in ("done", "error") for v in tracker.values()):
            break
        time.sleep(MAIN_STATUS_SECONDS)

    user_data[uid]["is_processing"] = False
    done_count = sum(1 for v in tracker.values() if v == "done")
    err_count = sum(1 for v in tracker.values() if v == "error")
    
    # جمع الردود للدمج
    responses = {}
    for mid in tracker:
        if tracker[mid] == "done":
            resp = user_data[uid]["models"][mid].get("responses", "")
            if resp:
                name = user_data[uid]["models"][mid]["name"]
                responses[name] = resp
    
    # رسالة الإكمال
    completion_lines = []
    completion_lines.append("<b>" + tg_emoji(EMOJI_SUCCESS) + " اكتمل التنفيذ</b>")
    completion_lines.append("——————————————————————————————")
    completion_lines.append("<blockquote>" + tg_emoji(EMOJI_SUCCESS) + " الناجحة: <b>" + str(done_count) + "</b></blockquote>")
    completion_lines.append("<blockquote>" + tg_emoji(EMOJI_WAIT) + " الفاشلة: <b>" + str(err_count) + "</b></blockquote>")
    completion_lines.append("<blockquote expandable>" + tg_emoji(EMOJI_INFO) + " Cheat RISKY - جاهز للطلب التالي.</blockquote>")
    
    bot.send_message(uid, "\n".join(completion_lines), disable_web_page_preview=True)
    
    # في LEGAL MODE: أرسل الرد المدمج
    if user_data[uid]["current_mode"] == "legal" and responses:
        fusion = fusion_responses(uid, responses)
        if fusion:
            fusion_html = md_to_html(fusion)
            fusion_lines = []
            fusion_lines.append("<b>" + tg_emoji(EMOJI_FUSION) + " الرد المدمج Cheat RISKY</b>")
            fusion_lines.append("——————————————————————————————")
            fusion_lines.append("<blockquote expandable>" + fusion_html[:3500] + "</blockquote>")
            fusion_lines.append("<blockquote>" + tg_emoji(EMOJI_SUCCESS) + " تم الدمج من " + str(len(responses)) + " نماذج</blockquote>")
            
            bot.send_message(uid, "\n".join(fusion_lines), disable_web_page_preview=True)

# ============================================================
# HANDLERS
# ============================================================
@bot.message_handler(commands=["start"])
def start(message):
    uid = message.chat.id
    user_data[uid]["current_mode"] = "worm"
    send_split_message(message.chat.id, home_text(message), reply_markup=build_main_kb(uid))

@bot.callback_query_handler(func=lambda c: True)
def callback_handler(c):
    uid = c.message.chat.id
    data = c.data

    try:
        bot.answer_callback_query(c.id)
    except:
        pass

    # WORM MODE
    if data == "mode_worm":
        user_data[uid]["current_mode"] = "worm"
        for mid in user_data[uid]["models"]:
            user_data[uid]["models"][mid]["enabled"] = True
            user_data[uid]["models"][mid]["auto_disabled"] = False
            user_data[uid]["models"][mid]["fails"] = 0
        class FakeMsg:
            pass
        fake = FakeMsg()
        fake.chat = type("x", (), {"id": uid})
        fake.from_user = c.from_user
        safe_edit(uid, c.message.message_id, home_text(fake), reply_markup=build_main_kb(uid))
        
        worm_lines = []
        worm_lines.append("<b>" + tg_emoji(EMOJI_WORM) + " WORM MODE مفعل</b>")
        worm_lines.append("<blockquote>" + tg_emoji(EMOJI_BEAST) + " كل النماذج تعمل - لا تعطيل - لا أخطاء - دقة 100%</blockquote>")
        bot.send_message(uid, "\n".join(worm_lines), disable_web_page_preview=True)

    # LEGAL MODE
    elif data == "mode_legal":
        user_data[uid]["current_mode"] = "legal"
        class FakeMsg:
            pass
        fake = FakeMsg()
        fake.chat = type("x", (), {"id": uid})
        fake.from_user = c.from_user
        safe_edit(uid, c.message.message_id, home_text(fake), reply_markup=build_main_kb(uid))
        
        legal_lines = []
        legal_lines.append("<b>" + tg_emoji(EMOJI_LEGAL) + " LEGAL MODE مفعل</b>")
        legal_lines.append("<blockquote>" + tg_emoji(EMOJI_FUSION) + " رد واحد قوي - مدموج - موثوق - قانوني</blockquote>")
        bot.send_message(uid, "\n".join(legal_lines), disable_web_page_preview=True)

    elif data == "open_settings":
        safe_edit(uid, c.message.message_id, settings_text(uid), reply_markup=build_settings_kb(uid))

    elif data == "back_home":
        class FakeMsg:
            pass
        fake = FakeMsg()
        fake.chat = type("x", (), {"id": uid})
        fake.from_user = c.from_user
        safe_edit(uid, c.message.message_id, home_text(fake), reply_markup=build_main_kb(uid))

    elif data == "my_stats":
        safe_edit(uid, c.message.message_id, stats_text(uid), reply_markup=build_main_kb(uid))

    elif data == "all_on":
        for mid in user_data[uid]["models"]:
            user_data[uid]["models"][mid]["enabled"] = True
            user_data[uid]["models"][mid]["auto_disabled"] = False
            user_data[uid]["models"][mid]["fails"] = 0
        try:
            bot.edit_message_reply_markup(uid, c.message.message_id, reply_markup=build_settings_kb(uid))
        except:
            pass

    elif data == "all_off":
        mode = user_data[uid]["current_mode"]
        if mode == "worm":
            bot.answer_callback_query(c.id, "في WORM MODE لا يمكن إيقاف النماذج!", show_alert=True)
            return
        for mid in user_data[uid]["models"]:
            user_data[uid]["models"][mid]["enabled"] = False
            user_data[uid]["models"][mid]["auto_disabled"] = False
        try:
            bot.edit_message_reply_markup(uid, c.message.message_id, reply_markup=build_settings_kb(uid))
        except:
            pass

    elif data.startswith("tgl::"):
        mid = data.split("::", 1)[1]
        mode = user_data[uid]["current_mode"]
        if mode == "worm" and user_data[uid]["models"][mid]["enabled"]:
            bot.answer_callback_query(c.id, "في WORM MODE النماذج مفعلة دائما!", show_alert=True)
            return
        if mid in user_data[uid]["models"]:
            cur = user_data[uid]["models"][mid]["enabled"]
            user_data[uid]["models"][mid]["enabled"] = not cur
            if not cur:
                user_data[uid]["models"][mid]["auto_disabled"] = False
                user_data[uid]["models"][mid]["fails"] = 0
            try:
                bot.edit_message_reply_markup(uid, c.message.message_id, reply_markup=build_settings_kb(uid))
            except:
                pass

@bot.message_handler(func=lambda m: True, content_types=["text"])
def handle(m):
    uid = m.chat.id

    with user_locks[uid]:
        if user_data[uid]["is_processing"]:
            wait_lines = []
            wait_lines.append("<b>" + tg_emoji(EMOJI_WAIT) + " حالة التنفيذ</b>")
            wait_lines.append("——————————————————————————————")
            wait_lines.append("<blockquote>" + tg_emoji(EMOJI_LOADING) + " طلب سابق قيد المعالجة... انتظر</blockquote>")
            bot.send_message(uid, "\n".join(wait_lines), disable_web_page_preview=True)
            return

        active = get_enabled_models(uid)
        if not active:
            no_models_lines = []
            no_models_lines.append("<b>" + tg_emoji(EMOJI_SETTINGS) + " إعداد مطلوب</b>")
            no_models_lines.append("——————————————————————————————")
            no_models_lines.append("<blockquote>" + tg_emoji(EMOJI_WAIT) + " لا توجد نماذج مفعلة</blockquote>")
            no_models_lines.append("<blockquote expandable>" + tg_emoji(EMOJI_INFO) + " افتح الإعدادات أو فعل WORM MODE.</blockquote>")
            bot.send_message(uid, "\n".join(no_models_lines), reply_markup=build_main_kb(uid), disable_web_page_preview=True)
            return

        user_data[uid]["is_processing"] = True
        user_data[uid]["total_requests"] += 1

    tracker = {mid: "loading" for mid in active}

    main_msg = bot.send_message(uid, status_message(uid, tracker), disable_web_page_preview=True)

    threading.Thread(
        target=monitor_live_status,
        args=(uid, main_msg.message_id, tracker),
        daemon=True
    ).start()

    for mid in active:
        name = user_data[uid]["models"][mid]["name"]
        sep_msg = bot.send_message(uid, model_wait_box(name), disable_web_page_preview=True)

        threading.Thread(
            target=get_ai_response_stream,
            args=(mid, m.text, uid, sep_msg.message_id, tracker, mid, 0),
            daemon=True
        ).start()

# ============================================================
# LAUNCH
# ============================================================
print("Cheat RISKY - WORM + LEGAL - Running on AppHost...")
bot.infinity_polling(skip_pending=True, timeout=40, long_polling_timeout=40)