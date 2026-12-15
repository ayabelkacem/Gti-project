import pandas as pd
import numpy as np
import shap
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler

features = ["avg_gpi_3m", "avg_prod_3m", "qual_stability_std_3m", "current_gpi"]
target = "target_gpi_next_month"

train = pd.read_csv("train_axe1.csv")
test = pd.read_csv("test_axe1.csv")
train["qual_stability_std_3m"] = train["qual_stability_std_3m"].fillna(0)
test["qual_stability_std_3m"] = test["qual_stability_std_3m"].fillna(0)

X_train, y_train = train[features], train[target]
X_test = test[features]

scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

model = LinearRegression()
model.fit(X_train_scaled, y_train)

# ---- SHAP explainer for a linear model ----
explainer = shap.LinearExplainer(model, X_train_scaled)
shap_values = explainer(X_test_scaled)

# ---- Build a readable explanation per collaborator ----
results = []
for i in range(len(test)):
    row = test.iloc[i]
    contributions = shap_values.values[i]
    predicted = model.predict(X_test_scaled[i].reshape(1, -1))[0]

    # Sort features by absolute contribution, biggest impact first
    feature_impacts = sorted(zip(features, contributions), key=lambda x: abs(x[1]), reverse=True)

    explanation_parts = []
    for feat, impact in feature_impacts:
        direction = "augmente" if impact > 0 else "diminue"
        explanation_parts.append(f"{feat} {direction} le score prédit de {abs(impact):.2f} pts")

    results.append({
        "USR_MATRICULE": row["USR_MATRICULE"],
        "current_gpi": row["current_gpi"],
        "predicted_gpi": predicted,
        "top_factor": feature_impacts[0][0],
        "top_factor_impact": feature_impacts[0][1],
        "explanation": " ; ".join(explanation_parts),
    })

results_df = pd.DataFrame(results)
print(results_df[["USR_MATRICULE", "current_gpi", "predicted_gpi", "top_factor", "explanation"]].to_string(index=False))

results_df.to_csv("axe4_shap_axe1_explanations.csv", index=False)
print("\nSaved: axe4_shap_axe1_explanations.csv")