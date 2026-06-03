# =========================================================
# SMART HOME AI ENERGY TRAIN MODULE
# Author : ChatGPT
# =========================================================

# =========================================================
# IMPORT LIBRARY
# =========================================================

import pandas as pd
import numpy as np
import joblib

from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)

# =========================================================
# LOAD DATASET
# energy.csv gồm:
#
# date,kwh
# 2025-01-01,12.5
# 2025-01-02,13.2
# =========================================================

df = pd.read_csv(
    "energy.csv",
    parse_dates=["date"]
)

print("===================================")
print("TOTAL DATA:", len(df))
print("===================================")

# =========================================================
# FEATURE ENGINEERING
# =========================================================

# ---------------------------------
# DAY
# ---------------------------------

df["day"] = df["date"].dt.day

# ---------------------------------
# MONTH
# ---------------------------------

df["month"] = df["date"].dt.month

# ---------------------------------
# WEEKDAY
# Monday = 0
# Sunday = 6
# ---------------------------------

df["weekday"] = df["date"].dt.weekday

# ---------------------------------
# WEEKEND
# ---------------------------------

df["is_weekend"] = df["weekday"].apply(
    lambda x: 1 if x >= 5 else 0
)

# ---------------------------------
# SEASON
#
# 0 = Spring
# 1 = Summer
# 2 = Autumn
# 3 = Winter
# ---------------------------------

def get_season(month):

    # SPRING
    if month in [2, 3, 4]:
        return 0

    # SUMMER
    elif month in [5, 6, 7, 8]:
        return 1

    # AUTUMN
    elif month in [9, 10, 11]:
        return 2

    # WINTER
    else:
        return 3

df["season"] = df["month"].apply(get_season)

# =========================================================
# LAG FEATURE
#
# Học hành vi điện ngày trước
# =========================================================

df["prev_day_kwh"] = df["kwh"].shift(1)

# =========================================================
# MOVING AVERAGE
#
# Trung bình 3 ngày gần nhất
# =========================================================

df["avg_3day"] = (
    df["kwh"]
    .rolling(window=3)
    .mean()
)

# =========================================================
# XÓA DÒNG NULL
# =========================================================

df.dropna(inplace=True)

# =========================================================
# FEATURE / TARGET
# =========================================================

features = [
    "day",
    "month",
    "weekday",
    "is_weekend",
    "season",
    "prev_day_kwh",
    "avg_3day"
]

X = df[features]

y = df["kwh"]

# =========================================================
# TRAIN / TEST SPLIT
# =========================================================

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    shuffle=False
)

# =========================================================
# RANDOM FOREST MODEL
# =========================================================

model = RandomForestRegressor(

    n_estimators=500,

    max_depth=15,

    min_samples_split=2,

    min_samples_leaf=1,

    random_state=42,

    n_jobs=-1
)

# =========================================================
# TRAIN MODEL
# =========================================================

print("===================================")
print("TRAINING AI MODEL...")
print("===================================")

model.fit(X_train, y_train)

print("TRAIN SUCCESS!")

# =========================================================
# PREDICT
# =========================================================

y_pred = model.predict(X_test)

# =========================================================
# EVALUATION
# =========================================================

mae = mean_absolute_error(
    y_test,
    y_pred
)

rmse = np.sqrt(
    mean_squared_error(
        y_test,
        y_pred
    )
)

r2 = r2_score(
    y_test,
    y_pred
)

accuracy = r2 * 100

print("\n===================================")
print("MODEL EVALUATION")
print("===================================")

print(f"MAE  : {mae:.2f} kWh")

print(f"RMSE : {rmse:.2f} kWh")

print(f"R2   : {r2:.4f}")

print(f"ACCURACY ~ {accuracy:.2f}%")

# =========================================================
# SAVE MODEL
# =========================================================

joblib.dump(
    model,
    "smart_home_energy_model.joblib"
)

print("\n===================================")
print("MODEL SAVED!")
print("smart_home_energy_model.joblib")
print("===================================")

# =========================================================
# SAVE FEATURE LIST
# =========================================================

joblib.dump(
    features,
    "smart_home_energy_features.joblib"
)

print("FEATURE FILE SAVED!")

# =========================================================
# DEMO PREDICT NEXT 7 DAYS
# =========================================================

print("\n===================================")
print("DEMO PREDICT NEXT 7 DAYS")
print("===================================")

last_date = df["date"].max()

future_dates = pd.date_range(
    start=last_date + pd.Timedelta(days=1),
    periods=7
)

future_df = pd.DataFrame()

future_df["date"] = future_dates

future_df["day"] = future_df["date"].dt.day

future_df["month"] = future_df["date"].dt.month

future_df["weekday"] = future_df["date"].dt.weekday

future_df["is_weekend"] = future_df["weekday"].apply(
    lambda x: 1 if x >= 5 else 0
)

future_df["season"] = future_df["month"].apply(
    get_season
)

# Lấy dữ liệu gần nhất

last_kwh = df["kwh"].iloc[-1]

avg_3day = df["kwh"].tail(3).mean()

future_df["prev_day_kwh"] = last_kwh

future_df["avg_3day"] = avg_3day

# Predict

future_pred = model.predict(
    future_df[features]
)

future_df["predicted_kwh"] = future_pred

# =========================================================
# HIỂN THỊ
# =========================================================

for i in range(len(future_df)):

    print(
        f"""
Date : {future_df.iloc[i]['date'].date()}
Predict kWh : {future_df.iloc[i]['predicted_kwh']:.2f}
"""
    )

print("\n===================================")
print("TRAIN MODULE FINISHED")
print("===================================")