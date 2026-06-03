import numpy as np
import pandas as pd
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report

# ==============================
# TẠO DATASET GIẢ LẬP
# ==============================

np.random.seed(42)

data = []

for _ in range(3000):

    temp = np.random.uniform(20, 60)
    hum = np.random.uniform(30, 90)
    mq7 = np.random.uniform(100, 800)
    mq2 = np.random.uniform(100, 900)

    # Điều kiện cháy giả lập
    if (temp > 45 and mq2 > 600) or (mq7 > 650) or (mq2 > 750):
        label = 1  # FIRE
    else:
        label = 0  # SAFE

    data.append([temp, hum, mq7, mq2, label])

df = pd.DataFrame(data, columns=["temp", "hum", "mq7", "mq2", "label"])

# ==============================
# TRAIN MODEL
# ==============================

X = df[["temp", "hum", "mq7", "mq2"]]
y = df["label"]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

model = RandomForestClassifier(n_estimators=200)
model.fit(X_train, y_train)

# ==============================
# ĐÁNH GIÁ
# ==============================

y_pred = model.predict(X_test)

print("===== MODEL REPORT =====")
print(classification_report(y_test, y_pred))

# ==============================
# LƯU MODEL
# ==============================

joblib.dump(model, "fire_model.pkl")

print("🔥 fire_model.pkl đã được tạo thành công!")
