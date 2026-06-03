import os
import face_recognition
import pickle
import numpy as np

# Thư mục chứa ảnh khuôn mặt
data_dir = "dataimage/"

# Danh sách lưu đặc trưng khuôn mặt và nhãn
known_face_encodings = []
known_face_names = []

# Quét tất cả thư mục trong dataimage (mỗi thư mục là tên của 1 người)
for person_name in os.listdir(data_dir):
    person_dir = os.path.join(data_dir, person_name)
    encodings = []
    
    # Duyệt tất cả ảnh trong thư mục của từng người
    for img_name in os.listdir(person_dir):
        img_path = os.path.join(person_dir, img_name)
        
        # Đọc ảnh và trích xuất đặc trưng khuôn mặt
        image = face_recognition.load_image_file(img_path)
        face_enc = face_recognition.face_encodings(image)

        if face_enc:  # Chỉ lấy nếu phát hiện khuôn mặt
            encodings.append(face_enc[0])
    
    if encodings:
        # Tính vector trung bình để mô hình nhận diện chính xác hơn
        avg_encoding = np.mean(encodings, axis=0)
        known_face_encodings.append(avg_encoding)
        known_face_names.append(person_name)

# Lưu model vào file
with open("face_model.pkl", "wb") as f:
    pickle.dump((known_face_encodings, known_face_names), f)

print(f"Training hoàn tất! Đã lưu {len(known_face_names)} khuôn mặt vào 'face_model.pkl'")
