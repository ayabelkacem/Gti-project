import pandas as pd
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import KFold, GroupKFold, cross_val_score
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, confusion_matrix
)
import json

features = ["gpi_slope_6m", "trend_fit_r2", "coef_variation", "gpi_mean", "gpi_std"]
target = "at_risk"

# ---- Load data ----
train_original = pd.read_csv("train_axe2.csv")
train_augmented = pd.read_csv("train_axe2_augmented.csv")
test = pd.read_csv("test_axe2.csv")

X_test = test[features]
y_test = test[target]


def evaluate(train_df, label, use_groups=False):
    X_train = train_df[features]
    y_train = train_df[target]

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    model = LogisticRegression(max_iter=1000)
    model.fit(X_train_scaled, y_train)

    pred = model.predict(X_test_scaled)
    pred_proba = model.predict_proba(X_test_scaled)[:, 1]

    acc = accuracy_score(y_test, pred)
    prec = precision_score(y_test, pred, zero_division=0)
    rec = recall_score(y_test, pred, zero_division=0)
    f1 = f1_score(y_test, pred, zero_division=0)
    try:
        auc = roc_auc_score(y_test, pred_proba)
    except ValueError:
        auc = float("nan")  # happens if test set has only one class

    cm = confusion_matrix(y_test, pred)

    # ---- Cross-validation on training set ----
    if use_groups:
        groups = train_df["group_id"]
        gkf = GroupKFold(n_splits=5)
        cv_acc = cross_val_score(model, X_train_scaled, y_train, cv=gkf, groups=groups, scoring="accuracy")
        cv_label = "GroupKFold"
    else:
        kf = KFold(n_splits=5, shuffle=True, random_state=42)
        cv_acc = cross_val_score(model, X_train_scaled, y_train, cv=kf, scoring="accuracy")
        cv_label = "KFold"

    print(f"\n========== {label} (n={len(train_df)}) — CV: {cv_label} ==========")
    print(f"Accuracy:  {acc:.4f}")
    print(f"Precision: {prec:.4f}")
    print(f"Recall:    {rec:.4f}")
    print(f"F1 score:  {f1:.4f}")
    print(f"ROC-AUC:   {auc:.4f}")
    print(f"CV Accuracy: mean={cv_acc.mean():.4f}, std={cv_acc.std():.4f}")
    print(f"Confusion matrix:\n{cm}")

    return {
        "n_rows": len(train_df),
        "accuracy": acc, "precision": prec, "recall": rec, "f1": f1, "roc_auc": auc,
        "cv_accuracy_mean": float(cv_acc.mean()), "cv_accuracy_std": float(cv_acc.std()),
        "confusion_matrix": cm.tolist(),
    }, model, scaler, pred, pred_proba


print("Comparing Logistic Regression on ORIGINAL vs AUGMENTED training data")
print("(Both evaluated on the same REAL, untouched test set)")

results_original, model_orig, scaler_orig, pred_orig, proba_orig = evaluate(train_original, "ORIGINAL", use_groups=False)
results_augmented, model_aug, scaler_aug, pred_aug, proba_aug = evaluate(train_augmented, "AUGMENTED", use_groups=True)

print("\n========== SUMMARY ==========")
print(f"{'Metric':<12}{'Original':<12}{'Augmented':<12}")
for k in ["accuracy", "precision", "recall", "f1", "roc_auc"]:
    print(f"{k:<12}{results_original[k]:<12.4f}{results_augmented[k]:<12.4f}")
print(f"{'cv_acc_std':<12}{results_original['cv_accuracy_std']:<12.4f}{results_augmented['cv_accuracy_std']:<12.4f}")

# ---- Coefficients (standardized, from augmented model — our final choice) ----
print("\n=== Standardized coefficients (Augmented model) ===")
for f, c in zip(features, model_aug.coef_[0]):
    print(f"  {f}: {c:.4f}")

# ---- Save final predictions ----
test_out = test.copy()
test_out["predicted_risk"] = pred_aug
test_out["risk_probability"] = proba_aug
test_out.to_csv("axe2_final_predictions.csv", index=False)

summary = {
    "features_used": features,
    "results_original": results_original,
    "results_augmented": results_augmented,
}
with open("axe2_final_summary.json", "w") as f:
    json.dump(summary, f, indent=2)

print("\nSaved: axe2_final_predictions.csv and axe2_final_summary.json")