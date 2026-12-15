import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest

df = pd.read_csv("dataset_final_40_full_history_floored.csv")
df = df.sort_values(["USR_MATRICULE", "ANNEE", "MOIS"]).reset_index(drop=True)

indicators = ["QUAL", "DEPASS"]

all_results = []

for user_id, group in df.groupby("USR_MATRICULE"):
    group = group.reset_index(drop=True)
    X = group[indicators].fillna(group[indicators].mean())

    if len(X) < 4 or X.nunique().sum() <= len(indicators):
        continue

    iso = IsolationForest(contamination=0.1, random_state=42)
    iso.fit(X)
    scores = iso.decision_function(X)

    for idx, score in enumerate(scores):
        all_results.append({
            "USR_MATRICULE": user_id,
            "ANNEE": group.loc[idx, "ANNEE"],
            "MOIS": group.loc[idx, "MOIS"],
            "QUAL": group.loc[idx, "QUAL"],
            "DEPASS": group.loc[idx, "DEPASS"],
            "isolation_score": score,
        })

iso_df_all = pd.DataFrame(all_results)

# Keep only the most anomalous ~5% of all collaborator-months, globally
cutoff = iso_df_all["isolation_score"].quantile(0.05)
iso_df = iso_df_all[iso_df_all["isolation_score"] <= cutoff].sort_values("isolation_score")

print(f"Total collaborator-months scored: {len(iso_df_all)}")
print(f"Cutoff score (5th percentile): {cutoff:.4f}")
print(f"Anomalies flagged (score <= cutoff): {len(iso_df)}")
print(f"Affected collaborators: {iso_df['USR_MATRICULE'].nunique()}")
print()
print(iso_df.to_string(index=False))

iso_df.to_csv("axe3_anomalies_isolation_forest.csv", index=False)
print("\nSaved: axe3_anomalies_isolation_forest.csv")

# ---- Compare with Z-score results ----
try:
    zscore_df = pd.read_csv("axe3_anomalies.csv")
    zscore_ids = set(zip(zscore_df["USR_MATRICULE"], zscore_df["ANNEE"], zscore_df["MOIS"]))
    iso_ids = set(zip(iso_df["USR_MATRICULE"], iso_df["ANNEE"], iso_df["MOIS"]))

    overlap = zscore_ids & iso_ids
    print(f"\n=== Comparison ===")
    print(f"Z-score anomalies: {len(zscore_ids)}")
    print(f"Isolation Forest anomalies: {len(iso_ids)}")
    print(f"Overlap (same collaborator+month flagged by both): {len(overlap)}")
    if overlap:
        print(f"Overlapping cases: {overlap}")
except FileNotFoundError:
    print("\n(axe3_anomalies.csv not found — run axe3_anomaly.py first for comparison)")