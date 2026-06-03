import requests
import pyodbc
import time

from datetime import datetime
from calendar import monthrange

# =========================================
# BLYNK
# =========================================

TOKEN = "YOUR_BLYNK_TOKEN"

BASE_GET = "https://blynk.cloud/external/api/get"
BASE_UPDATE = "https://blynk.cloud/external/api/update"

ENERGY_PIN = "V15"

# OUTPUT BLYNK
BILL_PIN = "V19"
MONTH_KWH_PIN = "V20"
TODAY_KWH_PIN = "V21"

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

print("===================================")
print("ENERGY MODULE STARTED")
print("===================================")

# =========================================
# GET BLYNK
# =========================================

def get_blynk(pin):

    try:

        url = f"{BASE_GET}?token={TOKEN}&{pin}"

        r = requests.get(url, timeout=5)

        return r.text.strip()

    except Exception as e:

        print("Get Blynk Error:", e)

        return "0"

# =========================================
# UPDATE BLYNK
# =========================================

def update_blynk(pin, value):

    try:

        url = f"{BASE_UPDATE}?token={TOKEN}&{pin}={value}"

        requests.get(url, timeout=5)

    except Exception as e:

        print("Update Blynk Error:", e)

# =========================================
# GIÁ ĐIỆN EVN
# =========================================

def calculate_bill(kwh):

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

    total *= 1.08

    return round(total)

# =========================================
# TỔNG ĐIỆN THÁNG
# =========================================

def get_month_total():

    cursor.execute("""

        SELECT ISNULL(SUM(DienNangTheoNgay),0)

        FROM B30EnergyDay

        WHERE MONTH(ThoiGian)=MONTH(GETDATE())
        AND YEAR(ThoiGian)=YEAR(GETDATE())

    """)

    row = cursor.fetchone()

    return float(row[0])

# =========================================
# CHECK ĐÃ SAVE HÔM NAY
# =========================================

def today_saved():

    cursor.execute("""

        SELECT COUNT(*)

        FROM B30EnergyDay

        WHERE CAST(ThoiGian AS DATE)=CAST(GETDATE() AS DATE)

    """)

    row = cursor.fetchone()

    return row[0] > 0

# =========================================
# CHECK ĐÃ SAVE THÁNG
# =========================================

def month_saved():

    cursor.execute("""

        SELECT COUNT(*)

        FROM B30EnergyMonth

        WHERE MONTH(Thang)=MONTH(GETDATE())
        AND YEAR(Thang)=YEAR(GETDATE())

    """)

    row = cursor.fetchone()

    return row[0] > 0

# =========================================
# INSERT DAY
# =========================================

def save_day(day_kwh, month_kwh, bill):

    try:

        cursor.execute("""

            INSERT INTO B30EnergyDay
            (
                DienNangTheoNgay,
                DienNangTheoThang,
                TienDien
            )

            VALUES (?, ?, ?)

        """,
        day_kwh,
        month_kwh,
        bill
        )

        conn.commit()

        print("Saved B30EnergyDay")

    except Exception as e:

        print("Save Day Error:", e)

# =========================================
# INSERT MONTH
# =========================================

def save_month(month_kwh, bill):

    try:

        cursor.execute("""

            INSERT INTO B30EnergyMonth
            (
                Thang,
                DienNangTieuThu,
                TienDien
            )

            VALUES (?, ?, ?)

        """,
        datetime.now().date(),
        month_kwh,
        bill
        )

        conn.commit()

        print("Saved B30EnergyMonth")

    except Exception as e:

        print("Save Month Error:", e)

# =========================================
# BIẾN
# =========================================

start_energy = None

last_hour = -1

# =========================================
# MAIN LOOP
# =========================================

while True:

    try:

        now = datetime.now()

        # =================================
        # ĐỌC PZEM
        # =================================

        total_energy = float(get_blynk(ENERGY_PIN))

        # =================================
        # INIT
        # =================================

        if start_energy is None:

            start_energy = total_energy

            print("Start Energy:", start_energy)

        # =================================
        # MỖI 1 TIẾNG
        # =================================

        if now.hour != last_hour:

            last_hour = now.hour

            # =============================
            # TÍNH ĐIỆN HÔM NAY
            # =============================

            today_kwh = total_energy - start_energy

            if today_kwh < 0:
                today_kwh = total_energy

            # =============================
            # ĐIỆN THÁNG
            # =============================

            month_total = (
                get_month_total() +
                today_kwh
            )

            # =============================
            # TIỀN ĐIỆN
            # =============================

            bill = calculate_bill(month_total)

            # =============================
            # UPDATE BLYNK
            # =============================

            update_blynk(
                BILL_PIN,
                int(bill)
            )

            update_blynk(
                MONTH_KWH_PIN,
                round(month_total, 2)
            )

            update_blynk(
                TODAY_KWH_PIN,
                round(today_kwh, 2)
            )

            # =============================
            # LOG
            # =============================

            print("===================================")
            print("TIME:", now)
            print("TODAY:", round(today_kwh, 2), "kWh")
            print("MONTH:", round(month_total, 2), "kWh")
            print("BILL:", format(bill, ","))
            print("===================================")

        # =================================
        # 23:59 SAVE DAY
        # =================================

        if now.hour == 23 and now.minute == 59:

            if not today_saved():

                today_kwh = total_energy - start_energy

                if today_kwh < 0:
                    today_kwh = total_energy

                month_total = (
                    get_month_total() +
                    today_kwh
                )

                bill = calculate_bill(
                    month_total
                )

                save_day(
                    today_kwh,
                    month_total,
                    bill
                )

                print("Daily Energy Saved")

        # =================================
        # CUỐI THÁNG
        # =================================

        last_day = monthrange(
            now.year,
            now.month
        )[1]

        if (
            now.day == last_day and
            now.hour == 23 and
            now.minute == 59
        ):

            if not month_saved():

                month_total = get_month_total()

                bill = calculate_bill(
                    month_total
                )

                save_month(
                    month_total,
                    bill
                )

                print("Monthly Energy Saved")

        # =================================
        # SLEEP
        # =================================

        time.sleep(60)

    except Exception as e:

        print("Energy Module Error:", e)

        time.sleep(5)