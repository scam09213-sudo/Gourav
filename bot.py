import telebot
import requests
import sqlite3
import os
from flask import Flask, request

# ================= CONFIG =================
BOT_TOKEN = os.environ.get("BOT_TOKEN") or "PASTE_BOT_TOKEN"
ADMIN_ID = 5885830322
API_KEY = "GOKU"
API_URL = "https://project-n1s8.onrender.com/"
# =========================================

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")
app = Flask(__name__)

# ================= DATABASE =================
db = sqlite3.connect("users.db", check_same_thread=False)
cursor = db.cursor()
cursor.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY)")
db.commit()


def save_user(uid):
    cursor.execute("INSERT OR IGNORE INTO users VALUES (?)", (uid,))
    db.commit()


# ================= START =================
@bot.message_handler(commands=["start"])
def start(message):
    save_user(message.from_user.id)
    bot.reply_to(
        message,
        "👋 <b>Welcome</b>\n\n"
        "📱 Send <b>10 digit mobile number</b>"
    )


# ================= NUMBER LOOKUP =================
@bot.message_handler(func=lambda m: m.text.isdigit() and len(m.text) == 10)
def lookup(message):
    save_user(message.from_user.id)
    num = message.text
    msg = bot.reply_to(message, "🔍 Searching...")

    try:
        r = requests.get(
            f"{API_URL}?num={num}&key={API_KEY}",
            timeout=15
        ).json()

        if r.get("status") != "found":
            bot.edit_message_text("❌ No data found", message.chat.id, msg.message_id)
            return

        text = "📊 <b>Number Details</b>\n\n"
        for i, d in enumerate(r.get("data", []), 1):
            text += (
                f"🔹 <b>Record {i}</b>\n"
                f"👤 Name: {d.get('name','N/A')}\n"
                f"🧑 Father: {d.get('fname','N/A')}\n"
                f"📱 Mobile: {d.get('mobile','N/A')}\n"
                f"📍 Address: {d.get('address','N/A')}\n"
                f"📡 Circle: {d.get('circle','N/A')}\n"
                f"🆔 ID: {d.get('id','N/A')}\n\n"
            )

        bot.edit_message_text(text, message.chat.id, msg.message_id)

    except:
        bot.edit_message_text("⚠️ Error occurred", message.chat.id, msg.message_id)


# ================= BROADCAST =================
@bot.message_handler(commands=["broadcast"])
def broadcast_start(message):
    if message.from_user.id != ADMIN_ID:
        return

    bot.reply_to(
        message,
        "📢 Send broadcast message\n"
        "✔️ HTML supported\n"
        "❌ No footer / no credits"
    )
    bot.register_next_step_handler(message, broadcast_send)


def broadcast_send(message):
    if message.from_user.id != ADMIN_ID:
        return

    cursor.execute("SELECT user_id FROM users")
    users = cursor.fetchall()

    sent = 0
    for (uid,) in users:
        try:
            bot.send_message(uid, message.text)
            sent += 1
        except:
            pass

    bot.reply_to(message, f"✅ Broadcast sent to <b>{sent}</b> users")


# ================= WEBHOOK =================
@app.route("/", methods=["POST"])
def webhook():
    update = telebot.types.Update.de_json(
        request.stream.read().decode("utf-8")
    )
    bot.process_new_updates([update])
    return "OK", 200


@app.route("/", methods=["GET"])
def home():
    return "Bot is running", 200


if __name__ == "__main__":
    bot.remove_webhook()
    bot.set_webhook(
        url="https://YOUR-RENDER-APP.onrender.com/"
    )
    app.run(host="0.0.0.0", port=10000)