import pandas as pd
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
import json

df = pd.read_csv("axe2_risk_table.csv")
features = ["gpi_slope_6m", "trend_fit_r2", "coef_variation", "gpi_mean", "gpi_std", "avg_assiduite", "nb_retards"]
target = "at_risk"

df["trend_fit_r2"] = df["trend_fit_r2"].fillna(0)
df["coef_variation"] = df["coef_variation"].fillna(0)
df["avg_assiduite"] = df["avg_assiduite"].fillna(df["avg_assiduite"].mean())
X = df[features]
y = df[target]

# ---- Scale ----
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# ---- Train final model directly on real data ----
print(f"Training rows: {len(y)} (at_risk: {y.sum()})")

final_model = LogisticRegression(max_iter=1000)
final_model.fit(X_scaled, y)
# ---- Predict on all 40 REAL collaborators (for the dashboard) ----
predictions = final_model.predict(X_scaled)
probabilities = final_model.predict_proba(X_scaled)[:, 1]

df_out = df.copy()
df_out["predicted_risk"] = predictions
df_out["risk_probability"] = probabilities

print("\n=== Final predictions on all 40 collaborators ===")
print(df_out[["USR_MATRICULE", "trend_status", "is_volatile", "at_risk", "predicted_risk", "risk_probability"]].to_string(index=False))

# ---- Coefficients ----
print("\n=== Standardized coefficients (final model) ===")
for f, c in zip(features, final_model.coef_[0]):
    print(f"  {f}: {c:.4f}")

# ---- Save everything ----
df_out.to_csv("axe2_final_predictions.csv", index=False)

summary = {
    "features_used": features,
    "n_real_rows": int(len(y)),
    "at_risk_real": int(y.sum()),
    "coefficients": {f: float(c) for f, c in zip(features, final_model.coef_[0])},
    "cv_performance_reference": {
        "accuracy": 0.9250,
        "precision": 0.9231,
        "recall": 0.8571,
        "f1": 0.8889,
        "roc_auc": 0.9615,
        "note": "From 5-fold cross-validation, no SMOTE (see axe2_smote_summary.json) — SMOTE tested but provided no benefit with expanded feature set"
    }
}
with open("axe2_final_model_summary.json", "w") as f:
    json.dump(summary, f, indent=2)

print("\nSaved: axe2_final_predictions.csv and axe2_final_model_summary.json")