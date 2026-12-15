import pandas as pd
import numpy as np
from scipy import stats

df = pd.read_csv("dataset_final_40_full_history_floored.csv")
df = df.sort_values(["USR_MATRICULE", "ANNEE", "MOIS"]).reset_index(drop=True)

def compute_slope_and_fit(group):
    """Compute the slope AND how well a straight line fits (R-squared)."""
    y = group["GPI"].values
    x = np.arange(len(y))
    if len(y) < 2:
        return np.nan, np.nan
    slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
    r_squared = r_value ** 2
    return slope, r_squared

def classify_status(slope):
    if pd.isna(slope):
        return "insufficient_data"
    elif slope < -3:
        return "Baisse Critique"
    elif -3 <= slope < -1.5:
        return "Baisse Significative"
    elif -1.5 <= slope < -0.5:
        return "Baisse Modérée"
    elif -0.5 <= slope <= 0.5:
        return "Stable"
    else:
        return "Progression"

results = []
for user_id, group in df.groupby("USR_MATRICULE"):
    slope, r_squared = compute_slope_and_fit(group)
    status = classify_status(slope)

    gpi_mean = group["GPI"].mean()
    gpi_std = group["GPI"].std()
    coef_variation = gpi_std / gpi_mean if gpi_mean != 0 else np.nan

    is_volatile = (r_squared < 0.3) and (coef_variation > 0.15)

    # --- NEW: Taux de présence (average attendance rate) ---
    avg_assiduite = group["ASSIDUITE"].mean()

    # --- NEW: Nombre de retards mensuels (count of months with a delay) ---
    # A "delay month" = DEPASS > 0 for that month (non-null and positive)
    nb_retards = (group["DEPASS"].fillna(0) > 0).sum()

    results.append({
        "USR_MATRICULE": user_id,
        "n_months": len(group),
        "gpi_slope_6m": slope,
        "trend_fit_r2": r_squared,
        "trend_status": status,
        "is_volatile": is_volatile,
        "gpi_start": group["GPI"].iloc[0],
        "gpi_end": group["GPI"].iloc[-1],
        "gpi_mean": gpi_mean,
        "gpi_std": gpi_std,
        "coef_variation": coef_variation,
        "avg_assiduite": avg_assiduite,
        "nb_retards": nb_retards,
    })

trend_df = pd.DataFrame(results)
trend_df.to_csv("axe2_trend_table.csv", index=False)

print(f"Total collaborators: {len(trend_df)}")
print()
print("Status distribution:")
print(trend_df["trend_status"].value_counts())
print()
print(trend_df.sort_values("gpi_slope_6m").to_string(index=False))
print()
print("Saved: axe2_trend_table.csv")