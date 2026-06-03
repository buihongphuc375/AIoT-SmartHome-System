import requests
import time
import pyodbc
import pandas as pd
import numpy as np
import joblib
from datetime import datetime, timedelta

# =========================================
# TELEGRAM TOKEN
# =========================================

TELEGRAM_TOKEN = "8216979115:AAGjdZYofOKXlUnGN3qNemjDdaGHuCEvi5E"

# =========================================
# TELEGRAM API
# =========================================

URL = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}"

# =========================================
# CONNECT SQL SERVER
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
# LOAD AI MODEL
# =========================================

model = joblib.load(
    "smart_home_energy_model.joblib"
)

print("AI Model Loaded!")

# =========================================
# MENU
# =========================================

MENU = """
🏠 SMART HOME MENU

1️⃣ Tiền điện tháng hiện tại
2️⃣ Tiền điện trung bình các tháng đã sử dụng
3️⃣ Dự đoán tiền điện tháng này
4️⃣ Tổng tiền điện trong năm

5️⃣ Điện năng tiêu thụ hôm nay
6️⃣ Thời điểm sử dụng điện cao nhất

7️⃣ Số lần cảnh báo cháy trong tháng
8️⃣ Số lần phát hiện lửa trong tháng

9️⃣ Số lần mở cửa bất thường

🔟 Thông số cảm biến cao nhất trong tháng
"""

# =========================================
# SEND MESSAGE
# =========================================

def send_message(chat_id, text):

    requests.post(
        f"{URL}/sendMessage",
        data={
            "chat_id": chat_id,
            "text": text
        }
    )
# =========================================
# TÍNH TIỀN ĐIỆN EVN 2026
# =========================================

def calculate_electricity_bill(kwh):

    total = 0

    tiers = [

        (50, 1984),

        (50, 2050),

        (100, 2380),

        (100, 2998),

        (100, 3350),

        (float('inf'), 3460)
    ]

    remain = kwh

    for limit, price in tiers:

        if remain <= 0:
            break

        used = min(remain, limit)

        total += used * price

        remain -= used

    # VAT 8%
    total *= 1.08

    return total
# =========================================
# HANDLE OPTION
# =========================================

def handle_option(text):

    # =====================================
    # 1. TIỀN ĐIỆN THÁNG HIỆN TẠI
    # =====================================

    if text == "1":

        cursor.execute("""
            SELECT TOP 1 TienDien
            FROM B30EnergyMonth
            ORDER BY Thang DESC
        """)

        row = cursor.fetchone()

        return f"💰 Tiền điện tháng hiện tại: {row[0]:,.0f} VNĐ"

    # =====================================
    # 2. TRUNG BÌNH TIỀN ĐIỆN
    # =====================================

    elif text == "2":

        cursor.execute("""
            SELECT AVG(TienDien)
            FROM B30EnergyMonth
        """)

        row = cursor.fetchone()

        return f"📊 Tiền điện trung bình: {row[0]:,.0f} VNĐ"

    # =====================================
    # 3. DỰ ĐOÁN THÁNG NÀY
    # =====================================

    elif text == "3":

            # ==============================
        # LẤY DỮ LIỆU THÁNG HIỆN TẠI
        # ==============================

        cursor.execute("""

            SELECT
                ThoiGian,
                DienNangTheoNgay

            FROM B30EnergyDay

            WHERE MONTH(ThoiGian) = MONTH(GETDATE())
            AND YEAR(ThoiGian) = YEAR(GETDATE())

            ORDER BY ThoiGian

        """)

        rows = cursor.fetchall()

        # Không có dữ liệu
        if len(rows) < 3:

            return "❌ Chưa đủ dữ liệu để AI dự đoán"

        # ==============================
        # DATAFRAME
        # ==============================

        data = []

        for row in rows:

            data.append([

                row.ThoiGian,
                row.DienNangTheoNgay

            ])

        # =========================================
        # CREATE DATAFRAME
        # =========================================

        df = pd.DataFrame(

            data,

            columns=[
                "date",
                "kwh"
            ]

        )

        df["date"] = pd.to_datetime(df["date"])

        # ==============================
        # FEATURE ENGINEERING
        # ==============================

        df["day"] = df["date"].dt.day

        df["month"] = df["date"].dt.month

        df["weekday"] = df["date"].dt.weekday

        df["is_weekend"] = df["weekday"].apply(
            lambda x: 1 if x >= 5 else 0
        )

        def get_season(month):

            if month in [2,3,4]:
                return 0

            elif month in [5,6,7,8]:
                return 1

            elif month in [9,10,11]:
                return 2

            return 3

        df["season"] = df["month"].apply(
            get_season
        )

        # ==============================
        # THÔNG TIN HIỆN TẠI
        # ==============================

        current_total_kwh = df["kwh"].sum()

        last_date = df["date"].max()

        current_day = last_date.day

        days_in_month = 31

        remain_days = days_in_month - current_day

        # ==============================
        # DỮ LIỆU GẦN NHẤT
        # ==============================

        prev_day_kwh = df["kwh"].iloc[-1]

        avg_3day = df["kwh"].tail(3).mean()

        # ==============================
        # PREDICT TƯƠNG LAI
        # ==============================

        future_total = 0

        for i in range(1, remain_days + 1):

            future_date = last_date + timedelta(days=i)

            day = future_date.day

            month = future_date.month

            weekday = future_date.weekday()

            is_weekend = 1 if weekday >= 5 else 0

            season = get_season(month)

            predict_df = pd.DataFrame([{

                "day": day,
                "month": month,
                "weekday": weekday,
                "is_weekend": is_weekend,
                "season": season,
                "prev_day_kwh": prev_day_kwh,
                "avg_3day": avg_3day

            }])

            pred_kwh = model.predict(
                predict_df
            )[0]

            pred_kwh = model.predict(predict_df)[0]

            future_total += pred_kwh

            prev_day_kwh = pred_kwh

        # ==============================
        # TỔNG KWH THÁNG
        # ==============================

        total_predict_kwh = (
            current_total_kwh +
            future_total
        )

        # ==============================
        # TÍNH TIỀN ĐIỆN
        # ==============================

        total_bill = calculate_electricity_bill(
            total_predict_kwh
        )

        # ==============================
        # RETURN
        # ==============================

        return f"""
    🤖 AI DỰ ĐOÁN THÁNG NÀY

    ⚡ Tổng điện năng:
    {total_predict_kwh:.2f} kWh

    💰 Tiền điện dự kiến:
    {total_bill:,.0f} VNĐ
    """

    # =====================================
    # 4. TỔNG TIỀN ĐIỆN NĂM
    # =====================================

    elif text == "4":

        cursor.execute("""
            SELECT SUM(TienDien)
            FROM B30EnergyMonth
        """)

        row = cursor.fetchone()

        return f"💵 Tổng tiền điện trong năm: {row[0]:,.0f} VNĐ"

    # =====================================
    # 5. ĐIỆN NĂNG HÔM NAY
    # =====================================

    elif text == "5":

        cursor.execute("""
            SELECT TOP 1 DienNangTheoNgay
            FROM B30EnergyDay
            ORDER BY ThoiGian DESC
        """)

        row = cursor.fetchone()

        return f"⚡ Điện năng hôm nay: {row[0]} kWh"

    # =====================================
    # 6. THỜI ĐIỂM DÙNG ĐIỆN CAO
    # =====================================

    elif text == "6":

        cursor.execute("""
            SELECT TOP 1 ThoiGian, DienNangTheoNgay
            FROM B30EnergyDay
            ORDER BY DienNangTheoNgay DESC
        """)

        row = cursor.fetchone()

        return f"""
📈 Thời điểm sử dụng điện cao nhất

🕒 {row[0]}
⚡ {row[1]} kWh
"""

    # =====================================
    # 7. CẢNH BÁO CHÁY
    # =====================================

    elif text == "7":
        cursor.execute("""
                SELECT ThoiGian
                FROM B00Log_Fire
                WHERE TrangThaiDuDoanAI LIKE N'%Cảnh báo%'
                OR TrangThaiDuDoanAI LIKE N'%Nguy hiểm%'
                ORDER BY ThoiGian DESC
            """)

        rows = cursor.fetchall()

        total = len(rows)

        result = f"🔥 Số lần cảnh báo cháy trong tháng: {total}\n\n"

        if total > 0:

                result += "📋 Danh sách:\n"

                for row in rows:

                    result += f"- {row[0]}\n"

        return result
    # =====================================
    # 8. PHÁT HIỆN LỬA
    # =====================================

    elif text == "8":

        cursor.execute("""
            SELECT ThoiGian
            FROM B00Log_Fire
            WHERE TrangThaiLua = N'Có lửa'
            ORDER BY ThoiGian DESC
        """)

        rows = cursor.fetchall()

        total = len(rows)

        result = f"🔥 Số lần phát hiện lửa trong tháng: {total}\n\n"

        if total > 0:

            result += "📋 Danh sách:\n"

            for row in rows:

                result += f"- {row[0]}\n"

        return result

    # =====================================
    # 9. MỞ CỬA BẤT THƯỜNG
    # =====================================

    elif text == "9":

        cursor.execute("""
            SELECT ThoiGian
            FROM B00Log_Door
            WHERE BatThuong = 1
            ORDER BY ThoiGian DESC
        """)

        rows = cursor.fetchall()

        total = len(rows)

        result = f"🚪 Số lần mở cửa bất thường: {total}\n\n"

        if total > 0:

            result += "📋 Danh sách:\n"

            for row in rows:

                result += f"- {row[0]}\n"

        return result
    # =====================================
    # 10. THÔNG SỐ CAO NHẤT
    # =====================================

    elif text == "10":

        cursor.execute("""
            SELECT
                MAX(NhietDo),
                MAX(DoAm),
                MAX(Gas),
                MAX(MQ7_CO)
            FROM B00Log_Fire
        """)

        row = cursor.fetchone()

        return f"""
📊 THÔNG SỐ CAO NHẤT THÁNG

🌡 Nhiệt độ cao nhất: {row[0]} °C
💧 Độ ẩm cao nhất: {row[1]} %
🔥 Gas cao nhất: {row[2]}
⚠️ MQ7 CO cao nhất: {row[3]}
"""

    else:

        return """
❌ Xin lỗi, vui lòng chọn đúng option trong danh sách.
"""

# =========================================
# RUN BOT
# =========================================

print("Bot đang chạy...")

# =========================================
# BỎ TOÀN BỘ TIN NHẮN CŨ
# =========================================

response = requests.get(
    f"{URL}/getUpdates"
).json()

if response["result"]:

    last_update_id = response["result"][-1]["update_id"] + 1

else:

    last_update_id = 0

while True:

    try:

        response = requests.get(
            f"{URL}/getUpdates"
        ).json()

        if response["ok"]:

            for update in response["result"]:

                update_id = update["update_id"]

                if update_id >= last_update_id:

                    last_update_id = update_id + 1

                    if "message" in update:

                        message = update["message"]

                        user_name = message["from"]["first_name"]

                        text = message.get("text", "").strip()

                        chat_id = message["chat"]["id"]

                        print("====================")
                        print("User:", user_name)
                        print("Message:", text)

                        # HANDLE OPTION
                        reply = handle_option(text)

                        # SEND RESULT
                        send_message(chat_id, reply)

                        # SEND MENU AGAIN
                        send_message(chat_id, MENU)

        time.sleep(1)

    except Exception as e:

        print("Lỗi:", e)

        time.sleep(5)