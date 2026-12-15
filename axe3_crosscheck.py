import pandas as pd
import numpy as np
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

# ---- Load everything ----
clusters_df = pd.read_csv("axe3_clusters.csv")
risk_df = pd.read_csv("axe2_risk_table.csv")  # has at_risk label
final_predictions = pd.read_csv("axe2_final_predictions.csv")  # has predicted_risk

zscore_anomalies = pd.read_csv("axe3_anomalies.csv")
iso_anomalies = pd.read_csv("axe3_anomalies_isolation_forest.csv")

anomaly_ids_zscore = set(zscore_anomalies["USR_MATRICULE"])
anomaly_ids_iso = set(iso_anomalies["USR_MATRICULE"])
anomaly_ids_any = anomaly_ids_zscore | anomaly_ids_iso

# ============================================================
# 1. Do anomalies concentrate in the "À Risque" cluster?
# ============================================================
print("=== 1. Anomalies vs Cluster Profile ===")
clusters_df["has_anomaly"] = clusters_df["USR_MATRICULE"].isin(anomaly_ids_any)

crosstab = pd.crosstab(clusters_df["profile_label"], clusters_df["has_anomaly"])
print(crosstab)
print()

# ============================================================
# 2. Do clusters/anomalies overlap with Axe 2's at_risk?
# ============================================================
print("=== 2. Cross-check with Axe 2 risk classification ===")
merged = clusters_df.drop(columns=["at_risk"], errors="ignore").merge(
    final_predictions[["USR_MATRICULE", "at_risk", "predicted_risk", "risk_probability"]],
    on="USR_MATRICULE", how="left"
)
merged["has_anomaly"] = merged["USR_MATRICULE"].isin(anomaly_ids_any)

print("At-risk rate by cluster profile:")
print(merged.groupby("profile_label")["at_risk"].agg(["mean", "sum", "count"]))
print()

print("At-risk rate among anomaly-flagged vs not:")
print(merged.groupby("has_anomaly")["at_risk"].agg(["mean", "sum", "count"]))
print()

# Collaborators flagged by ALL THREE signals: À Risque cluster + anomaly + Axe2 at_risk
triple_flagged = merged[
    (merged["profile_label"] == "À Risque") &
    (merged["has_anomaly"] == True) &
    (merged["at_risk"] == 1)
]
print(f"Collaborators flagged by all 3 signals (cluster + anomaly + risk model): {len(triple_flagged)}")
if len(triple_flagged) > 0:
    print(triple_flagged[["USR_MATRICULE", "profile_label", "risk_probability"]].to_string(index=False))
print()

merged.to_csv("axe3_crosscheck_summary.csv", index=False)

# ============================================================
# 3. Silhouette score for clustering quality
# ============================================================
print("=== 3. Silhouette Score ===")
features = ["gpi_mean", "coef_variation", "gpi_slope_6m", "avg_assiduite", "nb_retards"]
clusters_df["avg_assiduite"] = clusters_df["avg_assiduite"].fillna(clusters_df["avg_assiduite"].mean())
clusters_df["coef_variation"] = clusters_df["coef_variation"].fillna(0)

X = clusters_df[features]
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

score = silhouette_score(X_scaled, clusters_df["cluster"])
print(f"Silhouette score: {score:.4f}")
print("(Range: -1 to 1. Above 0.25-0.3 is considered reasonable for real-world, noisy data.)")
print()

print("Saved: axe3_crosscheck_summary.csv")