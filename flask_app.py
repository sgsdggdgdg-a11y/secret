import telebot
from telebot import types
import random
import os
import threading
import time
import requests
import json
from datetime import datetime
from flask import Flask

# ====== CONFIG ======
API_TOKEN = "8263800905:AAFAeOrhSXjRpItcFo6fz2ggGZ9IOtpslYM"
GROUP_ID = -1002461958168
ADMIN_ID = 6888966350

APP_URL = "https://amirhosein2010.pythonanywhere.com/"
DB_FILE = "secrets_v2.json"
SCHED_FILE = "schedule.json"
BIO_FILE = "bios.json"
# ====================

bot = telebot.TeleBot(API_TOKEN)
app = Flask(__name__)

WEEKS = ["شنبه", "یکشنبه", "دوشنبه", "سه شنبه", "چهارشنبه", "پنجشنبه", "جمعه"]
WEEK_MAP = {5: 0, 6: 1, 0: 2, 1: 3, 2: 4, 3: 5, 4: 6}

# ---------- DB ----------
def load_json(file, default):
    if not os.path.exists(file):
        return default
    try:
        with open(file, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return default

def save_json(file, data):
    with open(file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# ---------- KEEP ALIVE ----------
@app.route('/')
def home():
    return "Bot is Online!"

def keep_alive():
    while True:
        try:
            requests.get(APP_URL)
            requests.get(f"{APP_URL}/status")
        except requests.exceptions.RequestException as e:
            print(f"خطا در ارسال درخواست: {e}")

        time.sleep(300)

# ---------- START MENU ----------
@bot.message_handler(commands=['start'])
def send_welcome(message):
    if message.chat.type == 'private':
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        markup.add(types.KeyboardButton('🤫 گفتن راز'))
        markup.add(types.KeyboardButton('🖤 گفتن جمله سنگین'))

        if message.from_user.id == ADMIN_ID:
            markup.add(types.KeyboardButton('🗓 برنامه ریزی'))

        bot.send_message(message.chat.id, "سلام امیر؛ منوی مدیریت:", reply_markup=markup)

# ---------- SECRET (PRIVATE) ----------
@bot.message_handler(func=lambda m: m.text == '🤫 گفتن راز' and m.chat.type == 'private')
def ask_secret(message):
    msg = bot.send_message(message.chat.id, "رازت رو بفرست (متن، عکس، ویدیو، ویس یا آهنگ):")
    bot.register_next_step_handler(msg, save_secret)

def save_secret(message):
    secrets = load_json(DB_FILE, [])
    item = None

    if message.text:
        item = {"type": "text", "content": message.text}
    elif message.photo:
        item = {"type": "photo", "content": message.photo[-1].file_id, "caption": message.caption}
    elif message.video:
        item = {"type": "video", "content": message.video.file_id, "caption": message.caption}
    elif message.voice:
        item = {"type": "voice", "content": message.voice.file_id}
    elif message.audio:
        item = {"type": "audio", "content": message.audio.file_id, "caption": message.caption}

    if item:
        secrets.append(item)
        save_json(DB_FILE, secrets)
        bot.send_message(message.chat.id, "✅ راز با موفقیت ذخیره شد.")
    else:
        bot.send_message(message.chat.id, "❌ این فرمت رو نمی‌تونم ذخیره کنم.")

# ---------- BIO (PRIVATE) ----------
@bot.message_handler(func=lambda m: m.text == '🖤 گفتن جمله سنگین' and m.chat.type == 'private')
def ask_bio(message):
    msg = bot.send_message(message.chat.id, "جمله سنگینت رو بفرست 🖤")
    bot.register_next_step_handler(msg, save_bio)

def save_bio(message):
    if not message.text:
        bot.send_message(message.chat.id, "❌ فقط متن قبول میشه.")
        return

    bios = load_json(BIO_FILE, [])
    bios.append(message.text)
    save_json(BIO_FILE, bios)
    bot.send_message(message.chat.id, "✅ جمله ذخیره شد.")

# ---------- GROUP: .راز ----------
@bot.message_handler(func=lambda m: m.text == '.راز' and m.chat.id == GROUP_ID)
def group_secret(message):
    secrets = load_json(DB_FILE, [])
    if not secrets:
        bot.send_message(GROUP_ID, "📭 فعلاً رازی در صندوقچه نیست.")
        return

    chosen = random.choice(secrets)
    secrets.remove(chosen)
    save_json(DB_FILE, secrets)

    bot.send_message(GROUP_ID, "🤫 یک راز فاش شد:")
    t = chosen["type"]

    if t == "text":
        bot.send_message(GROUP_ID, chosen["content"])
    elif t == "photo":
        bot.send_photo(GROUP_ID, chosen["content"], caption=chosen.get("caption"))
    elif t == "video":
        bot.send_video(GROUP_ID, chosen["content"], caption=chosen.get("caption"))
    elif t == "voice":
        bot.send_voice(GROUP_ID, chosen["content"])
    elif t == "audio":
        bot.send_audio(GROUP_ID, chosen["content"], caption=chosen.get("caption"))

# ---------- GROUP: .بیو ----------
@bot.message_handler(func=lambda m: m.text == '.بیو' and m.chat.id == GROUP_ID)
def group_bio(message):
    bios = load_json(BIO_FILE, [])
    if not bios:
        bot.send_message(GROUP_ID, "📭 جمله‌ای موجود نیست.")
        return

    chosen = random.choice(bios)
    bios.remove(chosen)
    save_json(BIO_FILE, bios)
    bot.send_message(GROUP_ID, f"🖤 {chosen}")

# ---------- GROUP: .برنامه ----------
@bot.message_handler(func=lambda m: m.text == '.برنامه')
def group_sched(message):
    now = datetime.now()
    idx = WEEK_MAP.get(now.weekday(), 0)
    # اگر ساعت بعد از ۳ بعد از ظهر بود، برنامه فردا رو نشون بده
    day = WEEKS[(idx + 1) % 7] if now.hour >= 15 else WEEKS[idx]
    data = load_json(SCHED_FILE, {})
    bot.send_message(message.chat.id, f"📅 برنامه {day}:\n{data.get(day,'ثبت نشده')}")

# ---------- ADMIN: برنامه ----------
@bot.message_handler(func=lambda m: m.text == '🗓 برنامه ریزی' and m.from_user.id == ADMIN_ID)
def admin_sched(message):
    markup = types.InlineKeyboardMarkup()
    for d in WEEKS:
        markup.add(types.InlineKeyboardButton(d, callback_data=f"set_{d}"))
    bot.send_message(message.chat.id, "انتخاب روز برای تنظیم برنامه:", reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data.startswith("set_"))
def set_sched(call):
    day = call.data.split("_")[1]
    msg = bot.send_message(call.message.chat.id, f"برنامه {day} رو بفرست:")
    bot.register_next_step_handler(msg, lambda m: save_day(m, day))

def save_day(message, day):
    data = load_json(SCHED_FILE, {})
    data[day] = message.text
    save_json(SCHED_FILE, data)
    bot.send_message(message.chat.id, f"✅ برنامه {day} آپدیت شد.")

# ---------- RUN ----------
if __name__ == "__main__":
    # اجرای Keep Alive در ترد جداگانه
    threading.Thread(target=keep_alive, daemon=True).start()
    # اجرای Flask برای آنلاین موندن
    threading.Thread(target=lambda: app.run(host="0.0.0.0", port=8081), daemon=True).start()

    print("Bot is running...")
    bot.infinity_polling()