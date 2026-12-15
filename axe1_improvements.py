import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import KFold, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error

# ---- Load data ----
train = pd.read_csv("train_axe1.csv")
test = pd.read_csv("test_axe1.csv")

full_features = ["avg_gpi_3m", "avg_prod_3m", "depass_slope_3m", "qual_stability_std_3m", "current_gpi"]
reduced_features = ["avg_gpi_3m", "avg_prod_3m", "qual_stability_std_3m", "current_gpi"]  # without depass_slope_3m
target = "target_gpi_next_month"

for col in ["depass_slope_3m", "qual_stability_std_3m"]:
    train[col] = train[col].fillna(0)
    test[col] = test[col].fillna(0)

# ============================================================
# 1. CROSS-VALIDATION on training set
# ============================================================
print("=== 1. Cross-Validation (5-fold) on training set ===")

X_train_full = train[full_features]
y_train = train[target]

scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train_full)

kf = KFold(n_splits=5, shuffle=True, random_state=42)
model = LinearRegression()

mae_scores = -cross_val_score(model, X_train_scaled, y_train, cv=kf, scoring="neg_mean_absolute_error")
rmse_scores = np.sqrt(-cross_val_score(model, X_train_scaled, y_train, cv=kf, scoring="neg_mean_squared_error"))

print(f"MAE per fold:  {np.round(mae_scores, 2)}")
print(f"RMSE per fold: {np.round(rmse_scores, 2)}")
print(f"MAE  mean={mae_scores.mean():.2f}  std={mae_scores.std():.2f}")
print(f"RMSE mean={rmse_scores.mean():.2f}  std={rmse_scores.std():.2f}")
print("(High std relative to mean = results are unstable across folds — worth mentioning as a limitation)")
print()

# ============================================================
# 2. TEST WITHOUT depass_slope_3m
# ============================================================
print("=== 2. Model without depass_slope_3m ===")

X_train_full_scaled = StandardScaler().fit_transform(train[full_features])
X_test_full_scaled = StandardScaler().fit(train[full_features]).transform(test[full_features])

X_train_reduced = train[reduced_features]
X_test_reduced = test[reduced_features]
y_test = test[target]

scaler_full = StandardScaler().fit(train[full_features])
X_train_full_s = scaler_full.transform(train[full_features])
X_test_full_s = scaler_full.transform(test[full_features])

scaler_red = StandardScaler().fit(X_train_reduced)
X_train_red_s = scaler_red.transform(X_train_reduced)
X_test_red_s = scaler_red.transform(X_test_reduced)

model_full = LinearRegression().fit(X_train_full_s, y_train)
pred_full = model_full.predict(X_test_full_s)
mae_full = mean_absolute_error(y_test, pred_full)
rmse_full = np.sqrt(mean_squared_error(y_test, pred_full))

model_red = LinearRegression().fit(X_train_red_s, y_train)
pred_red = model_red.predict(X_test_red_s)
mae_red = mean_absolute_error(y_test, pred_red)
rmse_red = np.sqrt(mean_squared_error(y_test, pred_red))

print(f"With depass_slope_3m    -> MAE: {mae_full:.4f}, RMSE: {rmse_full:.4f}")
print(f"Without depass_slope_3m -> MAE: {mae_red:.4f}, RMSE: {rmse_red:.4f}")
print("(If very close, dropping the feature is justified and simplifies the model)")
print()

# ============================================================
# 3. CONFIDENCE RANGE using test RMSE
# ============================================================
print("=== 3. Predictions with confidence range (± RMSE) ===")

test_out = test.copy()
test_out["predicted_gpi"] = pred_full
test_out["confidence_range"] = rmse_full
test_out["predicted_low"] = (test_out["predicted_gpi"] - rmse_full).clip(lower=0)
test_out["predicted_high"] = test_out["predicted_gpi"] + rmse_full

print(test_out[["USR_MATRICULE", "current_gpi", "predicted_gpi", "predicted_low", "predicted_high"]].to_string(index=False))
print()

# ============================================================
# 4. CHECK the two floored-to-zero collaborators
# ============================================================
print("=== 4. Behavior for collaborators with floored GPI (4366, 8102) ===")
flagged_ids = [4366, 8102]
check = test_out[test_out["USR_MATRICULE"].isin(flagged_ids)]
if len(check) > 0:
    print(check[["USR_MATRICULE", "current_gpi", "predicted_gpi", "predicted_low", "predicted_high"]].to_string(index=False))
else:
    print("Neither collaborator appears in the test set (they may only be in train).")
print()

# ---- Save enriched predictions ----
test_out.to_csv("axe1_predictions_with_confidence.csv", index=False)
print("Saved: axe1_predictions_with_confidence.csv")