import face_recognition
import cv2
import numpy as np
import pickle

# Ngưỡng để xác định có nhận diện đúng không (giảm xuống để chính xác hơn)
FACE_DISTANCE_THRESHOLD = 0.4  

# Tải model đã train
with open("face_model.pkl", "rb") as f:
    known_face_encodings, known_face_names = pickle.load(f)

# Mở camera
video_capture = cv2.VideoCapture(0)

while True:
    ret, frame = video_capture.read()
    if not ret:
        continue

    # Resize nhỏ lại để tăng tốc độ xử lý
    small_frame = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
    rgb_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)

    # Nhận diện khuôn mặt
    face_locations = face_recognition.face_locations(rgb_frame)
    face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

    for (top, right, bottom, left), face_enc in zip(face_locations, face_encodings):
        # Tính khoảng cách với từng khuôn mặt đã lưu
        distances = face_recognition.face_distance(known_face_encodings, face_enc)
        best_match_idx = np.argmin(distances)
        min_distance = distances[best_match_idx]

        # Nếu khoảng cách nhỏ hơn ngưỡng, nhận diện thành công
        if min_distance < FACE_DISTANCE_THRESHOLD:
            name = known_face_names[best_match_idx]
        else:
            name = "Nguoi la "

        # Chuyển kích thước về lại đúng tỷ lệ ảnh gốc
        top, right, bottom, left = top * 2, right * 2, bottom * 2, left * 2

        # Vẽ hình chữ nhật quanh khuôn mặt
        color = (0, 255, 0) if name != "Nguoi la " else (0, 0, 255)
        cv2.rectangle(frame, (left, top), (right, bottom), color, 2)

        # Hiển thị tên phía trên đầu
        cv2.rectangle(frame, (left, top - 35), (right, top), color, cv2.FILLED)
        cv2.putText(frame, name, (left + 6, top - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

    # Hiển thị cửa sổ video
    cv2.imshow("Face Recognition", frame)

    # Nhấn 'q' để thoát
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

# Giải phóng tài nguyên
video_capture.release()
cv2.destroyAllWindows()
