import pandas as pd
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import precision_score, recall_score, f1_score, accuracy_score

df = pd.read_csv("axe2_risk_table.csv")
features = ["gpi_slope_6m", "trend_fit_r2", "coef_variation", "gpi_mean", "gpi_std", "avg_assiduite", "nb_retards"]
target = "at_risk"

df["trend_fit_r2"] = df["trend_fit_r2"].fillna(0)
df["coef_variation"] = df["coef_variation"].fillna(0)
df["avg_assiduite"] = df["avg_assiduite"].fillna(df["avg_assiduite"].mean())

X = df[features]
y = df[target]

skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

thresholds = [0.3, 0.4, 0.5, 0.6, 0.7]
results = {t: {"true": [], "proba": []} for t in thresholds}

all_true, all_proba = [], []

for train_idx, val_idx in skf.split(X, y):
    X_train, X_val = X.iloc[train_idx], X.iloc[val_idx]
    y_train, y_val = y.iloc[train_idx], y.iloc[val_idx]

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_val_scaled = scaler.transform(X_val)

    model = LogisticRegression(max_iter=1000)
    model.fit(X_train_scaled, y_train)
    proba = model.predict_proba(X_val_scaled)[:, 1]

    all_true.extend(y_val.tolist())
    all_proba.extend(proba.tolist())

all_true = np.array(all_true)
all_proba = np.array(all_proba)

print("=== Performance at different probability thresholds ===\n")
print(f"{'Threshold':<12}{'Accuracy':<12}{'Precision':<12}{'Recall':<12}{'F1':<12}{'Flagged':<10}")

summary_rows = []
for t in thresholds:
    pred = (all_proba >= t).astype(int)
    acc = accuracy_score(all_true, pred)
    prec = precision_score(all_true, pred, zero_division=0)
    rec = recall_score(all_true, pred, zero_division=0)
    f1 = f1_score(all_true, pred, zero_division=0)
    n_flagged = pred.sum()

    print(f"{t:<12}{acc:<12.4f}{prec:<12.4f}{rec:<12.4f}{f1:<12.4f}{n_flagged:<10}")
    summary_rows.append({"threshold": t, "accuracy": acc, "precision": prec, "recall": rec, "f1": f1, "n_flagged": int(n_flagged)})

print(f"\nTotal actual at-risk collaborators: {all_true.sum()} / {len(all_true)}")

summary_df = pd.DataFrame(summary_rows)
summary_df.to_csv("axe2_threshold_analysis.csv", index=False)
print("\nSaved: axe2_threshold_analysis.csv")