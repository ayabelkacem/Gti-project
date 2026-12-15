import pandas as pd
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
import json

rng = np.random.default_rng(42)

df = pd.read_csv("axe2_risk_table.csv")
features = ["gpi_slope_6m", "trend_fit_r2", "coef_variation", "gpi_mean", "gpi_std"]
target = "at_risk"

df["trend_fit_r2"] = df["trend_fit_r2"].fillna(0)
df["coef_variation"] = df["coef_variation"].fillna(0)

def augment(train_fold, n_synth=3, noise_pct=0.05):
    """Create noise-injected synthetic rows from a real training fold."""
    synthetic_rows = []
    for _, row in train_fold.iterrows():
        for _ in range(n_synth):
            new_row = row.copy()
            for col in features:
                val = row[col]
                if pd.notna(val) and val != 0:
                    noise = rng.normal(0, abs(val) * noise_pct)
                    new_row[col] = val + noise
            synthetic_rows.append(new_row)
    synthetic_df = pd.DataFrame(synthetic_rows)
    return pd.concat([train_fold, synthetic_df], ignore_index=True)


def run_cv(use_augmentation, label):
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    X = df[features]
    y = df[target]

    all_true, all_pred, all_proba = [], [], []
    fold_metrics = []

    for fold_i, (train_idx, val_idx) in enumerate(skf.split(X, y)):
        train_fold = df.iloc[train_idx].copy()
        val_fold = df.iloc[val_idx].copy()

        if use_augmentation:
            train_fold = augment(train_fold)

        X_train = train_fold[features]
        y_train = train_fold[target]
        X_val = val_fold[features]
        y_val = val_fold[target]

        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_val_scaled = scaler.transform(X_val)

        model = LogisticRegression(max_iter=1000)
        model.fit(X_train_scaled, y_train)

        pred = model.predict(X_val_scaled)
        proba = model.predict_proba(X_val_scaled)[:, 1]

        all_true.extend(y_val.tolist())
        all_pred.extend(pred.tolist())
        all_proba.extend(proba.tolist())

        acc = accuracy_score(y_val, pred)
        fold_metrics.append(acc)
        print(f"  Fold {fold_i+1}: val_size={len(val_fold)}, at_risk_in_val={y_val.sum()}, accuracy={acc:.3f}")

    # ---- Aggregate metrics across ALL 40 real rows (each evaluated once) ----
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


print("=== WITHOUT augmentation ===")
results_no_aug = run_cv(use_augmentation=False, label="No Augmentation")

print("=== WITH augmentation (applied inside each training fold only) ===")
results_aug = run_cv(use_augmentation=True, label="With Augmentation")

print("========== FINAL COMPARISON (all 40 real collaborators evaluated) ==========")
print(f"{'Metric':<12}{'No Aug':<12}{'With Aug':<12}")
for k in ["accuracy", "precision", "recall", "f1", "roc_auc"]:
    print(f"{k:<12}{results_no_aug[k]:<12.4f}{results_aug[k]:<12.4f}")

summary = {"no_augmentation": results_no_aug, "with_augmentation": results_aug}
with open("axe2_cv_summary.json", "w") as f:
    json.dump(summary, f, indent=2)

print("\nSaved: axe2_cv_summary.json")