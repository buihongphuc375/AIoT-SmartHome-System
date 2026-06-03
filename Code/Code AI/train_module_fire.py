import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score
import joblib

# ===== 1. ĐỌC DỮ LIỆU =====
df = pd.read_csv("sensor_data.csv")

# ===== 2. CLEAN DATA =====
df = df.dropna()

# ===== 3. CHỌN FEATURE (PHÙ HỢP REALTIME) =====
features = ['temp', 'humidity', 'mq2_raw', 'mq7_raw', 'flame']

X = df[features]
y = df['label']

# ===== 4. CHIA DATA =====
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)

# ===== 5. TRAIN MODEL =====
model = RandomForestClassifier(
    n_estimators=150,
    max_depth=8,
    class_weight="balanced",
    random_state=42
)

model.fit(X_train, y_train)

# ===== 6. ĐÁNH GIÁ =====
y_pred = model.predict(X_test)

print("\n📊 Accuracy:", accuracy_score(y_test, y_pred))
print("\n📊 Report:\n", classification_report(y_test, y_pred))

# ===== 7. FEATURE IMPORTANCE =====
importances = model.feature_importances_
for f, imp in zip(features, importances):
    print(f"{f}: {round(imp,3)}")

# ===== 8. LƯU MODEL =====
joblib.dump(model, "fire_model.joblib")

print("\n✅ Model saved: fire_model.joblib")
