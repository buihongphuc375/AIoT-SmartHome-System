import requests
import time
import csv
import joblib
import pandas as pd
import pyodbc

from datetime import datetime

# =========================================
# BLYNK
# =========================================

TOKEN = "l4ZnklkDt66yMBh3NeoE_V9dwEVTgUOP"

BASE_GET = "https://blynk.cloud/external/api/get"
BASE_UPDATE = "https://blynk.cloud/external/api/update"

# =========================================
# TELEGRAM
# =========================================

TELEGRAM_TOKEN = "8216979115:AAGjdZYofOKXlUnGN3qNemjDdaGHuCEvi5E"
CHAT_ID = "8121017585"

# =========================================
# FILE + MODEL
# =========================================

CSV_FILE = "datafire.csv"

model = joblib.load("fire_model.joblib")

# =========================================
# SQL SERVER
# =========================================

conn = pyodbc.connect(
    'DRIVER={ODBC Driver 17 for SQL Server};'
    'SERVER=localhost;'
    'DATABASE=SmartHome;'
    'UID=sa;'
    'PWD=123456;'
)

cursor = conn.cursor()

print("Connected SQL Server!")

# =========================================
# SETTING
# =========================================

INTERVAL = 5

fire_active = False
ai_active = False

last_fire_time = 0
last_ai_time = 0

# =========================================
# SEND TELEGRAM
# =========================================

def send_telegram(msg):

    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"

    data = {
        "chat_id": CHAT_ID,
        "text": msg
    }

    try:

        requests.post(url, data=data)

    except:

        print("Lỗi gửi Telegram")


# =========================================
# GET DATA FROM BLYNK
# =========================================

def get(pin):

    try:

        url = f"{BASE_GET}?token={TOKEN}&{pin}"

        r = requests.get(url, timeout=5)

        return r.text.strip()

    except:

        return "0"


# =========================================
# CONTROL DEVICE
# =========================================

def control(pin, value):

    try:

        url = f"{BASE_UPDATE}?token={TOKEN}&{pin}={value}"

        requests.get(url, timeout=5)

    except:

        print("Lỗi điều khiển Blynk")


# =========================================
# SAVE CSV
# =========================================

def save_csv(row):

    with open(CSV_FILE, "a", newline="", encoding="utf-8") as f:

        writer = csv.writer(f)

        writer.writerow(row)

# =========================================
# SAVE SQL
# =========================================

def save_sql(
    temp,
    hum,
    mq2,
    mq7,
    flame_status,
    ai_status
):

    try:

        cursor.execute("""

            INSERT INTO B00Log_Fire
            (
                NhietDo,
                DoAm,
                Gas,
                MQ7_CO,
                TrangThaiLua,
                TrangThaiDuDoanAI
            )

            VALUES
            (
                ?, ?, ?, ?, ?, ?
            )

        """,

        temp,
        hum,
        mq2,
        mq7,
        flame_status,
        ai_status
        )

        conn.commit()

    except Exception as e:

        print("SQL Error:", e)
# =========================================
# READ SENSOR
# =========================================

def read_all():

    temp = float(get("v11"))
    hum = float(get("v13"))
    mq2 = float(get("v14"))
    mq7 = float(get("v15"))
    flame = int(float(get("v10")))

    return temp, hum, mq2, mq7, flame


# =========================================
# FIRE ACTION
# =========================================

def fire_action():

    # còi
    control("v0", 1)

    # relay
    control("v1", 1)

    # led
    control("v2", 1)

    # quạt
    control("v4", 1)

    # bơm
    control("v16", 1)

    # tắt nguồn phụ
    control("v3", 0)


# =========================================
# AI ACTION
# =========================================

def ai_action():

    # relay
    control("v1", 1)

    # led
    control("v2", 1)

    # quạt
    control("v4", 1)

    # bơm
    control("v16", 1)


# =========================================
# RESET SYSTEM
# =========================================

def reset_system():

    control("v0", 0)
    control("v1", 0)
    control("v2", 0)
    control("v4", 0)
    control("v16", 0)

    # mở nguồn phụ lại
    control("v3", 1)


# =========================================
# START
# =========================================

print("===================================")
print("MODULE FIRE AI STARTED")
print("===================================")

send_telegram("🔥 Hệ thống AI phát hiện cháy đã khởi động")

# =========================================
# LOOP
# =========================================

while True:

    try:

        temp, hum, mq2, mq7, flame = read_all()

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # =====================================
        # AI PREDICT
        # =====================================

        predict_df = pd.DataFrame([{

        "temp": temp,
        "humidity": hum,
        "mq2_raw": mq2,
        "mq7_raw": mq7,
        "flame": flame

        }])
        prediction = model.predict(predict_df)[0]

        # =====================================
        # FIRE REAL
        # =====================================

        if flame == 1:

            # chỉ thông báo 1 lần
            if not fire_active:

                print("🔥 PHÁT HIỆN LỬA")

                print(
                    f"Temp={temp} | "
                    f"Hum={hum} | "
                    f"MQ2={mq2} | "
                    f"MQ7={mq7}"
                )

                send_telegram(
                    "🔥 PHÁT HIỆN LỬA TRONG PHÒNG BẾP"
                )

            fire_active = True

            last_fire_time = time.time()

            fire_action()

            save_csv([
                now,
                temp,
                hum,
                mq2,
                mq7,
                flame,
                "FLAME"
            ])
            save_sql(
                temp,
                hum,
                mq2,
                mq7,
                "Có lửa",
                "Nguy hiểm"
            )

        else:

            # =================================
            # RESET FIRE
            # =================================

            if fire_active and time.time() - last_fire_time > 10:

                reset_system()

                fire_active = False

                print("✅ Hết trạng thái cháy")

                send_telegram(
                    "✅ Phòng bếp đã trở lại trạng thái an toàn"
                )

            # =================================
            # AI FIRE PREDICT
            # =================================

            if prediction == 1 and mq2 > 900:

                # chỉ print / tele khi mới xuất hiện
                if not ai_active:

                    print("⚠️ AI PHÁT HIỆN NGUY CƠ CHÁY")

                    print(
                        f"Temp={temp} | "
                        f"Hum={hum} | "
                        f"MQ2={mq2} | "
                        f"MQ7={mq7}"
                    )

                    send_telegram(
                        "⚠️ AI PHÁT HIỆN NGUY CƠ CHÁY"
                    )

                ai_active = True

                last_ai_time = time.time()

                ai_action()

                save_csv([
                    now,
                    temp,
                    hum,
                    mq2,
                    mq7,
                    flame,
                    "AI"
                ])
                save_sql(
                    temp,
                    hum,
                    mq2,
                    mq7,
                    "Không có lửa",
                    "Cảnh báo nguy cơ cháy"
                )

            else:

                # =============================
                # RESET AI
                # =============================

                if ai_active and time.time() - last_ai_time > 10:

                    reset_system()

                    ai_active = False

                    print("✅ AI đánh giá an toàn trở lại")

                    send_telegram(
                        "✅ AI đánh giá phòng bếp đã an toàn"
                    )

        time.sleep(INTERVAL)

    except Exception as e:

        print("Lỗi:", e)

        time.sleep(5)