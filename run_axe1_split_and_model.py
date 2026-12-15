import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.pipeline import Pipeline


SRC = Path(r"c:\Users\LENOVO\Desktop\Projet Gti\axe1_feature_table.csv")
TRAIN_OUT = Path(r"c:\Users\LENOVO\Desktop\Projet Gti\train_axe1.csv")
TEST_OUT = Path(r"c:\Users\LENOVO\Desktop\Projet Gti\test_axe1.csv")
METRICS_OUT = Path(r"c:\Users\LENOVO\Desktop\Projet Gti\axe1_metrics.json")

FEATURES = [
    "avg_gpi_3m",
    "avg_prod_3m",
    "depass_slope_3m",
    "qual_stability_std_3m",
    "current_gpi",
]
TARGET = "target_gpi_next_month"


def assign_target_sequence_months(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df = df.sort_values(["USR_MATRICULE", "target_year", "target_month"]).reset_index(drop=True)
    df["target_seq_month"] = df.groupby("USR_MATRICULE").cumcount() + 4
    return df


def main() -> None:
    df = pd.read_csv(SRC)
    df = assign_target_sequence_months(df)

    train = df[df["target_seq_month"].isin([4, 5])].copy()
    test = df[df["target_seq_month"] == 6].copy()

    train.to_csv(TRAIN_OUT, index=False, encoding="utf-8-sig")
    test.to_csv(TEST_OUT, index=False, encoding="utf-8-sig")

    baseline_pred = test["current_gpi"].astype(float)
    y_test = test[TARGET].astype(float)
    baseline_mae = mean_absolute_error(y_test, baseline_pred)
    baseline_rmse = float(np.sqrt(mean_squared_error(y_test, baseline_pred)))

    model = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("regressor", LinearRegression()),
        ]
    )

    X_train = train[FEATURES].astype(float)
    y_train = train[TARGET].astype(float)
    X_test = test[FEATURES].astype(float)

    model.fit(X_train, y_train)
    model_pred = model.predict(X_test)
    model_mae = mean_absolute_error(y_test, model_pred)
    model_rmse = float(np.sqrt(mean_squared_error(y_test, model_pred)))

    metrics = {
        "train_rows": int(len(train)),
        "test_rows": int(len(test)),
        "train_unique_users": int(train["USR_MATRICULE"].nunique()),
        "test_unique_users": int(test["USR_MATRICULE"].nunique()),
        "baseline_mae": float(baseline_mae),
        "baseline_rmse": float(baseline_rmse),
        "model_mae": float(model_mae),
        "model_rmse": float(model_rmse),
        "features": FEATURES,
        "target": TARGET,
    }

    METRICS_OUT.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    print(f"WROTE {TRAIN_OUT}")
    print(f"WROTE {TEST_OUT}")
    print(f"train_rows={len(train)}")
    print(f"test_rows={len(test)}")
    print(f"train_unique_users={train['USR_MATRICULE'].nunique()}")
    print(f"test_unique_users={test['USR_MATRICULE'].nunique()}")
    print(f"baseline_mae={baseline_mae:.6f}")
    print(f"baseline_rmse={baseline_rmse:.6f}")
    print(f"model_mae={model_mae:.6f}")
    print(f"model_rmse={model_rmse:.6f}")
    print(f"WROTE {METRICS_OUT}")
    print(train.head(5).to_string(index=False))
    print(test.head(5).to_string(index=False))


if __name__ == "__main__":
    main()
