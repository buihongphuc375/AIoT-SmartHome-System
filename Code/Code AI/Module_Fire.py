import requests
import time
import csv
import joblib
from datetime import datetime

TOKEN="l4ZnklkDt66yMBh3NeoE_V9dwEVTgUOP"
BASE_GET="https://blynk.cloud/external/api/get"
BASE_UPDATE="https://blynk.cloud/external/api/update"

TELEGRAM_TOKEN="8216979115:AAGjdZYofOKXlUnGN3qNemjDdaGHuCEvi5E"
CHAT_ID="8121017585"

CSV_FILE="datafire.csv"

INTERVAL=5
model = joblib.load("fire_model.joblib")

fire_active=False
ai_active=False
last_fire_time=0
last_ai_time=0


def send_telegram(msg):

    url=f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"

    data={
        "chat_id":CHAT_ID,
        "text":msg
    }

    requests.post(url,data=data)


def get(pin):

    url=f"{BASE_GET}?token={TOKEN}&{pin}"

    r=requests.get(url)

    return r.text.strip()


def control(pin,value):

    url=f"{BASE_UPDATE}?token={TOKEN}&{pin}={value}"

    requests.get(url)


def save_csv(row):

    with open(CSV_FILE,"a",newline="") as f:

        writer=csv.writer(f)

        writer.writerow(row)


def read_all():

    temp=float(get("v11"))
    hum=float(get("v13"))
    mq2=float(get("v14"))
    mq7=float(get("v15"))
    flame=int(get("v10"))

    return temp,hum,mq2,mq7,flame


def fire_action():

    control("v0",1)
    control("v1",1)
    control("v2",1)
    control("v4",1)
    control("v16",1)
    control("v3",0)


def ai_action():

    control("v1",1)
    control("v2",1)
    control("v4",1)
    control("v16",1)


def reset_system():

    control("v0",0)
    control("v1",0)
    control("v2",0)
    control("v4",0)
    control("v16",0)
    control("v3",1)


while True:

    temp, hum, mq2, mq7, flame = read_all()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    print(temp, hum, mq2, mq7, flame)

    # ===== FIRE (ưu tiên cao nhất) =====
    if flame == 1:

        fire_active = True
        last_fire_time = time.time()

        fire_action()

        send_telegram("🔥 PHÁT HIỆN LỬA TRONG PHÒNG BẾP")

        save_csv([now, temp, hum, mq2, mq7, flame, "FLAME"])

    else:

        # reset FIRE
        if fire_active and time.time() - last_fire_time > 10:

            reset_system()
            fire_active = False

            send_telegram("✅ Phòng bếp đã trở lại trạng thái an toàn")

        # ===== AI chỉ chạy khi KHÔNG có lửa =====
        prediction = model.predict([[temp, hum, mq2, mq7, flame]])[0]

        print("AI Prediction:", prediction)

        if prediction == 1:

            if not ai_active:  # tránh spam
                send_telegram("🤖 AI PHÁT HIỆN NGUY CƠ CHÁY")

            ai_active = True
            last_ai_time = time.time()

            ai_action()

            save_csv([now, temp, hum, mq2, mq7, flame, "AI"])

        else:

            if ai_active and time.time() - last_ai_time > 10:

                reset_system()
                ai_active = False

                send_telegram("✅ Phòng bếp đã trở lại trạng thái an toàn")

    time.sleep(INTERVAL)
