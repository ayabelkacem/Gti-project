import pandas as pd
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
from imblearn.over_sampling import SMOTE
import json

df = pd.read_csv("axe2_risk_table.csv")
features = ["gpi_slope_6m", "trend_fit_r2", "coef_variation", "gpi_mean", "gpi_std", "avg_assiduite", "nb_retards"]
target = "at_risk"

df["trend_fit_r2"] = df["trend_fit_r2"].fillna(0)
df["coef_variation"] = df["coef_variation"].fillna(0)
df["avg_assiduite"] = df["avg_assiduite"].fillna(df["avg_assiduite"].mean())

def run_cv(use_smote, label):
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    X = df[features]
    y = df[target]

    all_true, all_pred, all_proba = [], [], []
    fold_metrics = []

    for fold_i, (train_idx, val_idx) in enumerate(skf.split(X, y)):
        X_train = X.iloc[train_idx].copy()
        y_train = y.iloc[train_idx].copy()
        X_val = X.iloc[val_idx].copy()
        y_val = y.iloc[val_idx].copy()

        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_val_scaled = scaler.transform(X_val)

        if use_smote:
            # k_neighbors must be less than the minority class count in this fold
            minority_count = y_train.sum()
            k = min(5, minority_count - 1) if minority_count > 1 else 1
            smote = SMOTE(random_state=42, k_neighbors=k)
            X_train_scaled, y_train = smote.fit_resample(X_train_scaled, y_train)

        model = LogisticRegression(max_iter=1000)
        model.fit(X_train_scaled, y_train)

        pred = model.predict(X_val_scaled)
        proba = model.predict_proba(X_val_scaled)[:, 1]

        all_true.extend(y_val.tolist())
        all_pred.extend(pred.tolist())
        all_proba.extend(proba.tolist())

        acc = accuracy_score(y_val, pred)
        fold_metrics.append(acc)
        n_train_after = len(y_train)
        print(f"  Fold {fold_i+1}: train_size_after={n_train_after}, val_size={len(X_val)}, at_risk_in_val={y_val.sum()}, accuracy={acc:.3f}")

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
    print(f"Per-fold accuracy std: {np.std(fold_metrics):.4f}")
    print()

    return {
        "accuracy": acc, "precision": prec, "recall": rec, "f1": f1, "roc_auc": auc,
        "fold_accuracy_std": float(np.std(fold_metrics))
    }


print("=== WITHOUT SMOTE ===")
results_no_smote = run_cv(use_smote=False, label="No SMOTE")

print("=== WITH SMOTE (applied inside each training fold only) ===")
results_smote = run_cv(use_smote=True, label="With SMOTE")

print("========== FINAL COMPARISON (all 40 real collaborators evaluated) ==========")
print(f"{'Metric':<12}{'No SMOTE':<12}{'With SMOTE':<12}")
for k in ["accuracy", "precision", "recall", "f1", "roc_auc"]:
    print(f"{k:<12}{results_no_smote[k]:<12.4f}{results_smote[k]:<12.4f}")

summary = {"no_smote": results_no_smote, "with_smote": results_smote}
with open("axe2_smote_summary.json", "w") as f:
    json.dump(summary, f, indent=2)

print("\nSaved: axe2_smote_summary.json")