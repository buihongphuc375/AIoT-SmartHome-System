import requests
from telegram.ext import Updater,CommandHandler,MessageHandler,Filters

TOKEN="8216979115:AAGjdZYofOKXlUnGN3qNemjDdaGHuCEvi5E"
BLYNK_TOKEN="oczx3aGcF5XIB4i_Edw0jATDfiaEunHD"

def start(update,context):

    update.message.reply_text(
        "Bot điều khiển cửa\n"
        "/open mở cửa\n"
        "/close đóng cửa"
    )


def open_door(update,context):

    requests.get(
    f"https://blynk.cloud/external/api/update?token={BLYNK_TOKEN}&V1=1"
    )

    update.message.reply_text("Đã mở cửa")


def close_door(update,context):

    requests.get(
    f"https://blynk.cloud/external/api/update?token={BLYNK_TOKEN}&V1=0"
    )

    update.message.reply_text("Đã đóng cửa")


def reply(update,context):

    text=update.message.text.lower()

    if text=="no":

        update.message.reply_text("🚨 Kích hoạt báo động")

        requests.get(
        f"https://blynk.cloud/external/api/update?token={BLYNK_TOKEN}&V8=1"
        )

    if text=="yes":

        update.message.reply_text("OK xác nhận chủ nhà")


updater=Updater(TOKEN,use_context=True)

dp=updater.dispatcher

dp.add_handler(CommandHandler("start",start))
dp.add_handler(CommandHandler("open",open_door))
dp.add_handler(CommandHandler("close",close_door))

dp.add_handler(MessageHandler(Filters.text,reply))

updater.start_polling()
updater.idle()
