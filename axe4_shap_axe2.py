import pandas as pd
import numpy as np
import shap
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

features = ["gpi_slope_6m", "trend_fit_r2", "coef_variation", "gpi_mean", "gpi_std", "avg_assiduite", "nb_retards"]
target = "at_risk"

df = pd.read_csv("axe2_risk_table.csv")
df["trend_fit_r2"] = df["trend_fit_r2"].fillna(0)
df["coef_variation"] = df["coef_variation"].fillna(0)
df["avg_assiduite"] = df["avg_assiduite"].fillna(df["avg_assiduite"].mean())

X = df[features]
y = df[target]

scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

model = LogisticRegression(max_iter=1000)
model.fit(X_scaled, y)

# ---- SHAP explainer for logistic regression ----
explainer = shap.LinearExplainer(model, X_scaled)
shap_values = explainer(X_scaled)

# ---- Build a readable explanation per collaborator ----
results = []
for i in range(len(df)):
    row = df.iloc[i]
    contributions = shap_values.values[i]
    risk_proba = model.predict_proba(X_scaled[i].reshape(1, -1))[0][1]

    feature_impacts = sorted(zip(features, contributions), key=lambda x: abs(x[1]), reverse=True)

    explanation_parts = []
    for feat, impact in feature_impacts:
        direction = "augmente" if impact > 0 else "diminue"
        explanation_parts.append(f"{feat} {direction} le risque de {abs(impact):.3f}")

    results.append({
        "USR_MATRICULE": row["USR_MATRICULE"],
        "at_risk_label": row["at_risk"],
        "risk_probability": risk_proba,
        "top_factor": feature_impacts[0][0],
        "top_factor_impact": feature_impacts[0][1],
        "explanation": " ; ".join(explanation_parts),
    })

results_df = pd.DataFrame(results)
results_df = results_df.sort_values("risk_probability", ascending=False)

print(results_df[["USR_MATRICULE", "at_risk_label", "risk_probability", "top_factor", "explanation"]].to_string(index=False))

results_df.to_csv("axe4_shap_axe2_explanations.csv", index=False)
print("\nSaved: axe4_shap_axe2_explanations.csv")