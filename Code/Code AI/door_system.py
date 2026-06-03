import cv2
import numpy as np
import pickle
import face_recognition
import requests
import os

# =================== CONFIG ===================
FACE_DISTANCE_THRESHOLD = 0.6
ESP32_URL = "http://192.168.74.189"   # phải có http://
TELEGRAM_TOKEN = "8216979115:AAGjdZYofOKXlUnGN3qNemjDdaGHuCEvi5E"
CHAT_ID = "8121017585"

# tải model khuôn mặt
with open("face_model.pkl", "rb") as f:
    known_face_encodings, known_face_names = pickle.load(f)

video_capture = cv2.VideoCapture(0)
unknown_counter = 0
MAX_ATTEMPTS = 5

# =================== FUNCTIONS ===================
def send_telegram_message(text):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    try:
        requests.post(url, data={"chat_id": CHAT_ID, "text": text})
    except Exception as e:
        print("⚠️ Không gửi được Telegram:", e)

def send_telegram_photo(img, caption=""):
    filename = "capture.jpg"
    cv2.imwrite(filename, img)
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendPhoto"
    try:
        with open(filename, "rb") as f:
            requests.post(url, data={"chat_id": CHAT_ID, "caption": caption}, files={"photo": f})
    except Exception as e:
        print("⚠️ Không gửi được ảnh Telegram:", e)
    finally:
        if os.path.exists(filename):
            os.remove(filename)

def esp32_control(action):  # "on" / "off" / "blink"
    try:
        r = requests.get(f"{ESP32_URL}/{action}", timeout=2)
        print(f"ESP32 >> {action} : {r.status_code}")
    except Exception as e:
        print("⚠️ ESP32 không kết nối được!", e)

# =================== MAIN LOOP ===================
while True:
    ret, frame = video_capture.read()
    if not ret:
        continue

    small_frame = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
    rgb_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)

    face_locations = face_recognition.face_locations(rgb_frame)
    face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

    for (top, right, bottom, left), face_enc in zip(face_locations, face_encodings):
        distances = face_recognition.face_distance(known_face_encodings, face_enc)
        best_match_idx = np.argmin(distances)
        min_distance = distances[best_match_idx]

        if min_distance < FACE_DISTANCE_THRESHOLD:
            name = known_face_names[best_match_idx]
        else:
            name = "Nguoi la"

        # scale lại khung
        top, right, bottom, left = top*2, right*2, bottom*2, left*2
        color = (0, 255, 0) if name != "Nguoi la" else (0, 0, 255)
        cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
        cv2.putText(frame, name, (left + 6, top - 6),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

        # xử lý mở cửa/cảnh báo
        if name == "phuc":
            esp32_control("on")
            send_telegram_message("✅ Phúc đã mở cửa")
            send_telegram_photo(frame, "Ảnh Phúc mở cửa")
            unknown_counter = 0
        else:
            unknown_counter += 1
            esp32_control("blink")
            send_telegram_message(f"🚨 Người lạ phát hiện! Lần {unknown_counter}")
            send_telegram_photo(frame, f"Ảnh người lạ lần {unknown_counter}")

            if unknown_counter >= MAX_ATTEMPTS:
                send_telegram_message("⚠️ Quá số lần! Chuyển sang mở cửa bằng vân tay")
                print("⚠️ Quá số lần! Dừng camera, yêu cầu mở bằng vân tay.")
                video_capture.release()
                cv2.destroyAllWindows()
                exit(0)  # thoát chương trình

    cv2.imshow("Face Recognition", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

video_capture.release()
cv2.destroyAllWindows()
