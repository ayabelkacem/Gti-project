import pandas as pd
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
import json

df = pd.read_csv("axe2_risk_table.csv")
features = ["gpi_slope_6m", "trend_fit_r2", "coef_variation", "gpi_mean", "gpi_std", "avg_assiduite", "nb_retards"]
target = "at_risk"

df["trend_fit_r2"] = df["trend_fit_r2"].fillna(0)
df["coef_variation"] = df["coef_variation"].fillna(0)
df["avg_assiduite"] = df["avg_assiduite"].fillna(df["avg_assiduite"].mean())

X = df[features]
y = df[target]


def run_cv(model_type, label):
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    all_true, all_pred, all_proba = [], [], []
    fold_metrics = []

    for fold_i, (train_idx, val_idx) in enumerate(skf.split(X, y)):
        X_train, X_val = X.iloc[train_idx], X.iloc[val_idx]
        y_train, y_val = y.iloc[train_idx], y.iloc[val_idx]

        if model_type == "logistic":
            scaler = StandardScaler()
            X_train_proc = scaler.fit_transform(X_train)
            X_val_proc = scaler.transform(X_val)
            model = LogisticRegression(max_iter=1000)
        else:  # random_forest — no scaling needed
            X_train_proc = X_train
            X_val_proc = X_val
            model = RandomForestClassifier(n_estimators=200, max_depth=4, random_state=42)

        model.fit(X_train_proc, y_train)
        pred = model.predict(X_val_proc)
        proba = model.predict_proba(X_val_proc)[:, 1]

        all_true.extend(y_val.tolist())
        all_pred.extend(pred.tolist())
        all_proba.extend(proba.tolist())

        acc = accuracy_score(y_val, pred)
        fold_metrics.append(acc)
        print(f"  Fold {fold_i+1}: val_size={len(X_val)}, at_risk_in_val={y_val.sum()}, accuracy={acc:.3f}")

    acc = accuracy_score(all_true, all_pred)
    prec = precision_score(all_true, all_pred, zero_division=0)
    rec = recall_score(all_true, all_pred, zero_division=0)
    f1 = f1_score(all_true, all_pred, zero_division=0)
    auc = roc_auc_score(all_true, all_proba)

    print(f"\n=== {label}: Aggregated over all 40 real collaborators (5-fold CV) ===")
    print(f"Accuracy:  {acc:.4f}")
    print(f"Precision: {prec:.4f}")
    print(f"Recall:    {rec:.4f}")
    print(f"F1 score:  {f1:.4f}")
    print(f"ROC-AUC:   {auc:.4f}")
    print(f"Per-fold accuracy std: {np.std(fold_metrics):.4f}\n")

    return {
        "accuracy": acc, "precision": prec, "recall": rec, "f1": f1, "roc_auc": auc,
        "fold_accuracy_std": float(np.std(fold_metrics))
    }


print("=== Logistic Regression ===")
results_lr = run_cv("logistic", "Logistic Regression")

print("=== Random Forest Classifier ===")
results_rf = run_cv("random_forest", "Random Forest Classifier")

print("========== FINAL COMPARISON ==========")
print(f"{'Metric':<12}{'Logistic':<12}{'RandomForest':<12}")
for k in ["accuracy", "precision", "recall", "f1", "roc_auc"]:
    print(f"{k:<12}{results_lr[k]:<12.4f}{results_rf[k]:<12.4f}")
print(f"{'fold_std':<12}{results_lr['fold_accuracy_std']:<12.4f}{results_rf['fold_accuracy_std']:<12.4f}")

# ---- Feature importance from Random Forest, for comparison to Logistic coefficients ----
rf_full = RandomForestClassifier(n_estimators=200, max_depth=4, random_state=42)
rf_full.fit(X, y)
print("\n=== Random Forest feature importances (trained on full data) ===")
for f, imp in zip(features, rf_full.feature_importances_):
    print(f"  {f}: {imp:.4f}")

summary = {"logistic_regression": results_lr, "random_forest": results_rf}
with open("axe2_model_comparison.json", "w") as f:
    json.dump(summary, f, indent=2)

print("\nSaved: axe2_model_comparison.json")