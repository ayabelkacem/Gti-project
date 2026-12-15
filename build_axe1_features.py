import pandas as pd
from pathlib import Path

SRC = Path(r"c:\Users\LENOVO\Desktop\Projet Gti\dataset_final_40_full_history_floored.csv")
OUT = Path(r"c:\Users\LENOVO\Desktop\Projet Gti\axe1_feature_table.csv")


def window_slope(series: pd.Series) -> float:
    values = series.dropna().astype(float)
    if len(values) < 2:
        return float("nan")

    x = pd.Series(range(1, len(values) + 1), dtype=float)
    return float(pd.Series(values.values).corr(x) * (values.std(ddof=0) / x.std(ddof=0))) if len(values) > 1 else float("nan")


def linear_slope(series: pd.Series) -> float:
    valid = series.dropna().astype(float)
    if len(valid) < 2:
        return float("nan")

    x = pd.Series(range(1, len(valid) + 1), dtype=float)
    y = valid.reset_index(drop=True)
    x_mean = x.mean()
    y_mean = y.mean()
    denom = ((x - x_mean) ** 2).sum()
    if denom == 0:
        return float("nan")
    return float((((x - x_mean) * (y - y_mean)).sum()) / denom)


def main():
    df = pd.read_csv(SRC)
    df = df.sort_values(["USR_MATRICULE", "ANNEE", "MOIS"]).reset_index(drop=True)

    required_cols = ["USR_MATRICULE", "ANNEE", "MOIS", "GPI", "PROD", "QUAL", "DEPASS"]
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    rows = []
    for user_id, g in df.groupby("USR_MATRICULE", sort=False):
        g = g.sort_values(["ANNEE", "MOIS"]).reset_index(drop=True)
        if len(g) < 4:
            continue

        for target_idx in range(3, len(g)):
            window = g.iloc[target_idx - 3 : target_idx].copy()
            target_row = g.iloc[target_idx]

            if len(window) < 3:
                continue

            depass_series = window["DEPASS"].astype(float)
            qual_series = window["QUAL"].astype(float)
            depass_slope = linear_slope(depass_series)

            if pd.isna(depass_slope):
                depass_trend_dir = "insufficient_data"
            elif depass_slope > 0:
                depass_trend_dir = "increasing"
            elif depass_slope < 0:
                depass_trend_dir = "decreasing"
            else:
                depass_trend_dir = "flat"

            rows.append(
                {
                    "USR_MATRICULE": user_id,
                    "window_start_year": int(window.iloc[0]["ANNEE"]),
                    "window_start_month": int(window.iloc[0]["MOIS"]),
                    "window_end_year": int(window.iloc[-1]["ANNEE"]),
                    "window_end_month": int(window.iloc[-1]["MOIS"]),
                    "target_year": int(target_row["ANNEE"]),
                    "target_month": int(target_row["MOIS"]),
                    "avg_gpi_3m": float(window["GPI"].astype(float).mean()),
                    "avg_prod_3m": float(window["PROD"].astype(float).mean()),
                    "depass_slope_3m": depass_slope,
                    "depass_trend_dir_3m": depass_trend_dir,
                    "qual_stability_std_3m": float(qual_series.std(ddof=0)),
                    "current_gpi": float(window.iloc[-1]["GPI"]),
                    "target_gpi_next_month": float(target_row["GPI"]),
                }
            )

    features = pd.DataFrame(rows)
    features = features.sort_values(["USR_MATRICULE", "target_year", "target_month"]).reset_index(drop=True)
    features.to_csv(OUT, index=False, encoding="utf-8-sig")

    print(f"WROTE {OUT}")
    print(f"rows={len(features)}")
    print(f"unique_users={features['USR_MATRICULE'].nunique()}")
    print(features.head(10).to_string(index=False))


if __name__ == "__main__":
    main()
