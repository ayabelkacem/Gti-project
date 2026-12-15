import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import KFold, GroupKFold, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error
import json

features = ["avg_gpi_3m", "avg_prod_3m", "qual_stability_std_3m", "current_gpi"]
target = "target_gpi_next_month"

# ---- Load data ----
train_original = pd.read_csv("train_axe1.csv")
train_augmented = pd.read_csv("train_axe1_augmented.csv")
test = pd.read_csv("test_axe1.csv")  # REAL test set, untouched, used for all evaluations

for df in [train_original, train_augmented, test]:
    df["qual_stability_std_3m"] = df["qual_stability_std_3m"].fillna(0)

X_test = test[features]
y_test = test[target]
def run_models(train_df, label, use_groups=False):
    X_train = train_df[features]
    y_train = train_df[target]

    baseline_pred = test["current_gpi"]
    baseline_mae = mean_absolute_error(y_test, baseline_pred)
    baseline_rmse = np.sqrt(mean_squared_error(y_test, baseline_pred))

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    lr = LinearRegression()
    lr.fit(X_train_scaled, y_train)
    pred_lr = lr.predict(X_test_scaled)
    mae_lr = mean_absolute_error(y_test, pred_lr)
    rmse_lr = np.sqrt(mean_squared_error(y_test, pred_lr))

    rf = RandomForestRegressor(n_estimators=200, max_depth=4, random_state=42)
    rf.fit(X_train, y_train)
    pred_rf = rf.predict(X_test)
    mae_rf = mean_absolute_error(y_test, pred_rf)
    rmse_rf = np.sqrt(mean_squared_error(y_test, pred_rf))

    if use_groups:
        groups = train_df["group_id"]
        gkf = GroupKFold(n_splits=5)
        cv_rmse_lr = np.sqrt(-cross_val_score(lr, X_train_scaled, y_train, cv=gkf, groups=groups, scoring="neg_mean_squared_error"))
        cv_rmse_rf = np.sqrt(-cross_val_score(rf, X_train, y_train, cv=gkf, groups=groups, scoring="neg_mean_squared_error"))
        cv_label = "GroupKFold (leakage-safe)"
    else:
        kf = KFold(n_splits=5, shuffle=True, random_state=42)
        cv_rmse_lr = np.sqrt(-cross_val_score(lr, X_train_scaled, y_train, cv=kf, scoring="neg_mean_squared_error"))
        cv_rmse_rf = np.sqrt(-cross_val_score(rf, X_train, y_train, cv=kf, scoring="neg_mean_squared_error"))
        cv_label = "KFold"

    print(f"\n========== {label} (n={len(train_df)}) — CV method: {cv_label} ==========")
    print(f"Baseline           -> MAE: {baseline_mae:.4f} | RMSE: {baseline_rmse:.4f}")
    print(f"Linear Regression  -> MAE: {mae_lr:.4f} | RMSE: {rmse_lr:.4f} | CV RMSE std: {cv_rmse_lr.std():.4f}")
    print(f"Random Forest      -> MAE: {mae_rf:.4f} | RMSE: {rmse_rf:.4f} | CV RMSE std: {cv_rmse_rf.std():.4f}")

    return {
        "n_rows": len(train_df),
        "cv_method": cv_label,
        "baseline": {"MAE": baseline_mae, "RMSE": baseline_rmse},
        "linear_regression": {"MAE": mae_lr, "RMSE": rmse_lr, "cv_rmse_std": float(cv_rmse_lr.std())},
        "random_forest": {"MAE": mae_rf, "RMSE": rmse_rf, "cv_rmse_std": float(cv_rmse_rf.std())},
    }, lr, rf, scaler, pred_lr, pred_rf
    

print("Comparing models on ORIGINAL vs AUGMENTED training data")
print("(Both evaluated on the same REAL, untouched test set)")

results_original, lr_orig, rf_orig, scaler_orig, pred_lr_orig, pred_rf_orig = run_models(train_original, "ORIGINAL TRAINING DATA", use_groups=False)
results_augmented, lr_aug, rf_aug, scaler_aug, pred_lr_aug, pred_rf_aug = run_models(train_augmented, "AUGMENTED TRAINING DATA", use_groups=True)
print("\n========== FINAL SUMMARY TABLE ==========")
print(f"{'Model':<20}{'Dataset':<12}{'MAE':<10}{'RMSE':<10}{'CV RMSE std':<12}")
print(f"{'Baseline':<20}{'-':<12}{results_original['baseline']['MAE']:<10.2f}{results_original['baseline']['RMSE']:<10.2f}{'-':<12}")
print(f"{'Linear Regression':<20}{'Original':<12}{results_original['linear_regression']['MAE']:<10.2f}{results_original['linear_regression']['RMSE']:<10.2f}{results_original['linear_regression']['cv_rmse_std']:<12.2f}")
print(f"{'Linear Regression':<20}{'Augmented':<12}{results_augmented['linear_regression']['MAE']:<10.2f}{results_augmented['linear_regression']['RMSE']:<10.2f}{results_augmented['linear_regression']['cv_rmse_std']:<12.2f}")
print(f"{'Random Forest':<20}{'Original':<12}{results_original['random_forest']['MAE']:<10.2f}{results_original['random_forest']['RMSE']:<10.2f}{results_original['random_forest']['cv_rmse_std']:<12.2f}")
print(f"{'Random Forest':<20}{'Augmented':<12}{results_augmented['random_forest']['MAE']:<10.2f}{results_augmented['random_forest']['RMSE']:<10.2f}{results_augmented['random_forest']['cv_rmse_std']:<12.2f}")

# ---- Pick overall best model (lowest RMSE on augmented data, since that's your final choice) ----
candidates = {
    "Linear Regression (augmented)": results_augmented["linear_regression"]["RMSE"],
    "Random Forest (augmented)": results_augmented["random_forest"]["RMSE"],
}
best_model_name = min(candidates, key=candidates.get)
print(f"\n--> Best model overall: {best_model_name}")

# ---- Build final predictions + alert rule using the best model on augmented training ----
threshold = 10
test_out = test.copy()

if "Linear Regression" in best_model_name:
    test_out["predicted_gpi"] = pred_lr_aug
    rmse_final = results_augmented["linear_regression"]["RMSE"]
else:
    test_out["predicted_gpi"] = pred_rf_aug
    rmse_final = results_augmented["random_forest"]["RMSE"]

test_out["predicted_low"] = (test_out["predicted_gpi"] - rmse_final).clip(lower=0)
test_out["predicted_high"] = test_out["predicted_gpi"] + rmse_final
test_out["alert"] = test_out["predicted_gpi"] < (test_out["current_gpi"] - threshold)

floored_ids = [4366, 8102]
test_out["was_floored"] = test_out["USR_MATRICULE"].isin(floored_ids)

print(f"\n{test_out['alert'].sum()} collaborators flagged for risk of decline (threshold={threshold} pts)")

test_out.to_csv("axe1_final_predictions.csv", index=False)

summary = {
    "features_used": features,
    "results_original": results_original,
    "results_augmented": results_augmented,
    "best_model": best_model_name,
    "alert_threshold": threshold,
    "alerts_flagged": int(test_out["alert"].sum()),
}

with open("axe1_final_summary.json", "w") as f:
    json.dump(summary, f, indent=2)

print("\nSaved: axe1_final_predictions.csv and axe1_final_summary.json")