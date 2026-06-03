import requests
from telegram.ext import Updater, CommandHandler

# ===== CONFIG =====
TELEGRAM_TOKEN = "8216979115:AAGjdZYofOKXlUnGN3qNemjDdaGHuCEvi5E"
ESP32_URL = "192.168.74.189"   # thay đúng IP ESP32 của bạn

# ===== HANDLERS =====
def start(update, context):
    update.message.reply_text(
        "🤖 FaceDoorBot sẵn sàng!\n"
        "Dùng lệnh:\n"
        "🔓 /open - mở cửa\n"
        "🔒 /close - đóng cửa\n"
        "🚨 /alert - bật cảnh báo"
    )

def open_door(update, context):
    try:
        requests.get(f"{ESP32_URL}/on")
        update.message.reply_text("✅ Đã mở cửa")
    except:
        update.message.reply_text("⚠️ Không kết nối được ESP32")

def close_door(update, context):
    try:
        requests.get(f"{ESP32_URL}/off")
        update.message.reply_text("❌ Đã đóng cửa")
    except:
        update.message.reply_text("⚠️ Không kết nối được ESP32")

def alert(update, context):
    try:
        requests.get(f"{ESP32_URL}/blink")
        update.message.reply_text("🚨 Đèn cảnh báo nhấp nháy")
    except:
        update.message.reply_text("⚠️ Không kết nối được ESP32")

# ===== MAIN =====
updater = Updater(TELEGRAM_TOKEN, use_context=True)
dp = updater.dispatcher

dp.add_handler(CommandHandler("start", start))
dp.add_handler(CommandHandler("open", open_door))
dp.add_handler(CommandHandler("close", close_door))
dp.add_handler(CommandHandler("alert", alert))

updater.start_polling()
updater.idle()
