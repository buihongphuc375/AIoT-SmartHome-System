import speech_recognition as sr
import csv
import os
from datetime import datetime

# File CSV để lưu lệnh
CSV_FILE = "voice_commands.csv"

# Nếu chưa có file CSV thì tạo mới với header
if not os.path.exists(CSV_FILE):
    with open(CSV_FILE, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(["time", "command"])  # tiêu đề cột

# Khởi tạo recognizer
recognizer = sr.Recognizer()

def listen_and_save():
    with sr.Microphone() as source:
        print("🎤 Hãy nói lệnh của bạn (VD: 'bật đèn phòng khách')...")
        recognizer.adjust_for_ambient_noise(source)  # lọc tạp âm
        audio = recognizer.listen(source)

        try:
            # Nhận diện bằng Google Speech Recognition
            command = recognizer.recognize_google(audio, language="vi-VN")
            print(f"👉 Bạn vừa nói: {command}")

            # Ghi vào file CSV
            with open(CSV_FILE, mode='a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([datetime.now().strftime("%Y-%m-%d %H:%M:%S"), command])

            print("✅ Lưu lệnh vào voice_commands.csv thành công!")

        except sr.UnknownValueError:
            print("⚠️ Không nhận diện được giọng nói.")
        except sr.RequestError:
            print("❌ Lỗi kết nối Google API.")

if __name__ == "__main__":
    while True:
        listen_and_save()
