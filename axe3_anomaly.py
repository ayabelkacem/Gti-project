import pandas as pd
import numpy as np

df = pd.read_csv("dataset_final_40_full_history_floored.csv")
df = df.sort_values(["USR_MATRICULE", "ANNEE", "MOIS"]).reset_index(drop=True)

indicators = ["PROD", "QUAL", "DEPASS"]  # ASSIDUITE excluded: confirmed static (36/40 zero variance)
def detect_anomalies_zscore(group, threshold=2.0, min_nonzero_months=3):
    """For each indicator, flag months where the value deviates > threshold std devs from that person's own mean.
    For PROD specifically, skip collaborators with too few non-zero months (unreliable baseline)."""
    anomalies = []
    for col in indicators:
        values = group[col]

        if col == "PROD":
            nonzero_count = (values != 0).sum()
            if nonzero_count < min_nonzero_months:
                continue  # not enough real data to establish a meaningful baseline for this person
        mean = values.mean()
        std = values.std()
        if std == 0 or pd.isna(std):
            z_scores = pd.Series([0] * len(values), index=values.index)
        else:
            z_scores = (values - mean) / std
        for idx, z in z_scores.items():
            if pd.notna(z) and abs(z) > threshold:
                pct_change = ((values[idx] - mean) / mean * 100) if mean != 0 else np.nan
                anomalies.append({
                    "USR_MATRICULE": group.loc[idx, "USR_MATRICULE"],
                    "ANNEE": group.loc[idx, "ANNEE"],
                    "MOIS": group.loc[idx, "MOIS"],
                    "indicator": col,
                    "value": values[idx],
                    "collaborator_mean": mean,
                    "z_score": z,
                    "pct_change": pct_change,
                    "direction": "baisse" if z < 0 else "hausse"
                })
    return anomalies

all_anomalies = []
for user_id, group in df.groupby("USR_MATRICULE"):
    group = group.reset_index(drop=True)
    all_anomalies.extend(detect_anomalies_zscore(group))

anomalies_df = pd.DataFrame(all_anomalies)
anomalies_df = anomalies_df.sort_values("z_score", key=abs, ascending=False)

print(f"Total anomalies detected: {len(anomalies_df)}")
print(f"Affected collaborators: {anomalies_df['USR_MATRICULE'].nunique()}")
print()
print("=== Top anomalies (sorted by severity) ===")
print(anomalies_df.head(20).to_string(index=False))

anomalies_df.to_csv("axe3_anomalies.csv", index=False)
print("\nSaved: axe3_anomalies.csv")