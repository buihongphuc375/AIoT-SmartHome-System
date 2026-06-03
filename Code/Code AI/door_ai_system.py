import cv2
import numpy as np
import pickle
import face_recognition
import requests
import time
import os
import pyodbc
# ===== CONFIG =====

BLYNK_TOKEN="oczx3aGcF5XIB4i_Edw0jATDfiaEunHD"

BLYNK_GET="https://blynk.cloud/external/api/get"
BLYNK_UPDATE="https://blynk.cloud/external/api/update"

TOUCH_SENSOR="V4"
RFID_STATUS="V5"

OPEN_DOOR="V2"
DOOR_LED="V6"
WAIT_LED="V1"

BUZZER="V8"

FACE_DISTANCE_THRESHOLD=0.6
MAX_ATTEMPTS=5

TELEGRAM_TOKEN="8216979115:AAGjdZYofOKXlUnGN3qNemjDdaGHuCEvi5E"
CHAT_ID="8121017585"

# ===== SQL SERVER =====

conn = pyodbc.connect(
    'DRIVER={ODBC Driver 17 for SQL Server};'
    'SERVER=localhost;'
    'DATABASE=SmartHome;'
    'UID=sa;'
    'PWD=123456;'
)

cursor = conn.cursor()

print("Connected SQL Server")

# ===== LOAD FACE MODEL =====

with open("face_model.pkl","rb") as f:
    known_face_encodings,known_face_names=pickle.load(f)

# ===== TELEGRAM =====

def send_message(text):

    try:
        url=f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"

        requests.post(url,data={
            "chat_id":CHAT_ID,
            "text":text
        })

    except:
        print("Telegram send message error")


def send_photo(img,caption=""):

    try:

        filename="capture.jpg"
        cv2.imwrite(filename,img)

        url=f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendPhoto"

        with open(filename,"rb") as f:

            requests.post(
                url,
                data={"chat_id":CHAT_ID,"caption":caption},
                files={"photo":f}
            )

        os.remove(filename)

    except:
        print("Telegram send photo error")

# ===== BLYNK =====

def get_blynk(pin):

    try:

        r=requests.get(
            f"{BLYNK_GET}?token={BLYNK_TOKEN}&{pin}",
            timeout=3
        )

        return r.text.strip()

    except:

        return "0"


def update_blynk(pin,value):

    try:

        requests.get(
            f"{BLYNK_UPDATE}?token={BLYNK_TOKEN}&{pin}={value}",
            timeout=3
        )

    except:

        print("Blynk update error")

# ===== SAVE SQL =====

def save_door_sql(
    card_status,
    face_status,
    abnormal
):

    try:

        cursor.execute("""

            INSERT INTO B00Log_Door
            (
                TrangThaiTheTu,
                TrangThaiKhuonMat,
                BatThuong
            )

            VALUES (?, ?, ?)

        """,
        card_status,
        face_status,
        abnormal
        )

        conn.commit()

        print("Saved Door SQL")

    except Exception as e:

        print("SQL Door Error:", e)

# ===== SAVE IMAGE =====

def save_image(frame):

    folder="images"

    if not os.path.exists(folder):
        os.makedirs(folder)

    filename=str(int(time.time()))+".jpg"

    path=os.path.join(folder,filename)

    cv2.imwrite(path,frame)

    return filename


# ===== FACE CAMERA =====

def run_face_camera():

    video=cv2.VideoCapture(0)

    if not video.isOpened():

        print("Camera error")
        return

    unknown_counter=0

    send_message("📷 Camera đang xác minh khuôn mặt")

    while True:

        # Nếu RFID mở cửa trong lúc AI chạy
        if get_blynk(RFID_STATUS)=="1":

            print("RFID mở cửa -> dừng AI")

            send_message("🔑 Cửa được mở bằng thẻ RFID")
            save_door_sql(
                "Hợp lệ",
                "Không sử dụng",
                0
            )

            video.release()
            cv2.destroyAllWindows()
            return

        ret,frame=video.read()

        if not ret:
            continue

        small=cv2.resize(frame,(0,0),fx=0.5,fy=0.5)
        rgb=cv2.cvtColor(small,cv2.COLOR_BGR2RGB)

        faces=face_recognition.face_locations(rgb)
        encodings=face_recognition.face_encodings(rgb,faces)

        for face_enc in encodings:

            distances=face_recognition.face_distance(
                known_face_encodings,
                face_enc
            )

            best=np.argmin(distances)
            min_distance=distances[best]

            # ===== FACE MATCH =====

            if min_distance < FACE_DISTANCE_THRESHOLD:

                name=known_face_names[best]

                print("Face detected:",name)

                send_message(f"✅ {name} mở cửa bằng khuôn mặt")

                save_door_sql(
                    "Không sử dụng",
                    f"Hợp lệ - {name}",
                    0
                )

                send_photo(frame,"Face unlock success")
            

                # ===== MỞ CỬA =====
                print("Opening door")

                # ===== OPEN =====

                update_blynk(OPEN_DOOR,1)
                update_blynk(DOOR_LED,1)
                update_blynk(WAIT_LED,0)

                send_message("🚪 Cửa đã mở")

                # ===== WAIT 20s =====

                time.sleep(20)

                # ===== WARNING =====

                send_message("⚠️ Cửa nhà bạn vẫn đang mở")

                update_blynk(BUZZER,1)

                print("Buzzer warning 10s")

                # ===== BUZZER 10s =====

                time.sleep(10)

                # ===== CLOSE =====

                update_blynk(BUZZER,0)

                update_blynk(OPEN_DOOR,0)
                update_blynk(DOOR_LED,0)

                send_message("🔒 Đã đóng cửa")

                print("Door closed")


                video.release()
                cv2.destroyAllWindows()

                return

            # ===== UNKNOWN PERSON =====

            else:

                unknown_counter+=1

                print("Unknown person",unknown_counter)

                send_photo(frame,"Unknown person")

                if unknown_counter>=MAX_ATTEMPTS:

                    send_message("⚠️ Phát hiện người lạ nhiều lần")
                    save_door_sql(
                        "Không hợp lệ",
                        "Người lạ",
                        1
                    )

                    update_blynk(BUZZER,1)

                    time.sleep(10)

                    update_blynk(BUZZER,0)

                    video.release()
                    cv2.destroyAllWindows()

                    return

        cv2.imshow("AI Camera",frame)

        if cv2.waitKey(1)==27:
            break

    video.release()
    cv2.destroyAllWindows()

# ===== MAIN LOOP =====

print("AI Door System Started")

while True:

    try:

        touch=get_blynk(TOUCH_SENSOR)

        if touch=="1":

            print("HC-SR04 sensor yêu cầu mở cửa")

            update_blynk(WAIT_LED,1)

            start=time.time()
            rfid_detected=False

            # ===== CHỜ 7 GIÂY RFID =====

        while time.time()-start < 7:

            if get_blynk(RFID_STATUS) == "1":

                print("RFID mở cửa -> dừng AI")

                # ===== SQL =====

                try:

                    save_door_sql(
                        "Hợp lệ",
                        "Không sử dụng",
                        0
                    )

                    print("RFID SQL SAVED")

                except Exception as e:

                    print("RFID SQL ERROR:", e)

                # ===== TELEGRAM =====

                send_message("🔑 Cửa được mở bằng thẻ RFID")

                # ===== OPEN DOOR =====

                update_blynk(OPEN_DOOR,1)
                update_blynk(DOOR_LED,1)
                update_blynk(WAIT_LED,0)

                
                send_message("🚪 Cửa đã mở")

                # ===== WAIT 20s =====

                time.sleep(20)

                # ===== WARNING =====

                send_message("⚠️ Cửa nhà bạn vẫn đang mở")

                update_blynk(BUZZER,1)

                print("Buzzer warning 10s")

                # ===== BUZZER 10s =====

                time.sleep(10)

                # ===== CLOSE =====

                update_blynk(BUZZER,0)

                update_blynk(OPEN_DOOR,0)
                update_blynk(DOOR_LED,0)

                send_message("🔒 Đã đóng cửa")

                print("Door closed")

                rfid_detected = True

                break

            time.sleep(1)
            # ===== KHÔNG CÓ RFID → AI =====

            if not rfid_detected:

                print("Không có RFID -> mở camera")

                run_face_camera()

            update_blynk(TOUCH_SENSOR,0)

        time.sleep(2)

    except:

        print("Loop error")

        time.sleep(3)
