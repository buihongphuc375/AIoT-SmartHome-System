import cv2
from deepface import DeepFace
import os

# Tắt cảnh báo TensorFlow
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("Không thể mở camera")
    exit()

prev_face = None
same_count = 0
frame_count = 0

while True:
    ret, frame = cap.read()
    if not ret:
        print("Không đọc được khung hình")
        break

    # Chuyển BGR (OpenCV) -> RGB (DeepFace)
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    try:
        frame_count += 1

        # Chỉ phân tích cảm xúc mỗi 5 frame để giảm tải
        if frame_count % 5 == 0:
            result = DeepFace.analyze(
                rgb_frame,
                actions=['emotion'],
                detector_backend="retinaface",   # backend chính xác hơn opencv
                enforce_detection=True
            )
            emotion = result[0]['dominant_emotion']
        else:
            emotion = None

        # Tính embedding để kiểm tra ảnh tĩnh
        embeddings = DeepFace.represent(
            rgb_frame,
            detector_backend="retinaface",
            enforce_detection=False
        )

        if len(embeddings) > 0:
            face_embedding = embeddings[0]['embedding']

            if prev_face is not None:
                diff = sum((a - b) ** 2 for a, b in zip(face_embedding, prev_face)) ** 0.5
                if diff < 10:  # Ngưỡng để coi là cùng một mặt
                    same_count += 1
                else:
                    same_count = 0

            prev_face = face_embedding

            # Cảnh báo nếu gương mặt không thay đổi quá lâu
            if same_count > 30:
                cv2.putText(frame, "⚠️ Canh bao: Co the dang dung anh tinh!",
                            (30, 50), cv2.FONT_HERSHEY_SIMPLEX,
                            0.8, (0, 0, 255), 2)
        else:
            print("⚠️ Không tìm thấy khuôn mặt trong frame này.")

        # Hiển thị cảm xúc (nếu có kết quả)
        if emotion:
            cv2.putText(frame, f"Emotion: {emotion}",
                        (30, 450), cv2.FONT_HERSHEY_SIMPLEX,
                        0.8, (255, 255, 255), 2)

    except Exception as e:
        print("Không nhận diện được khuôn mặt:", e)

    cv2.imshow("Check Face Real vs Static", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
