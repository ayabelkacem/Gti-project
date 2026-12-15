import pandas as pd
import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

df = pd.read_csv("axe2_risk_table.csv")

features = ["gpi_mean", "coef_variation", "gpi_slope_6m", "avg_assiduite", "nb_retards"]
df["avg_assiduite"] = df["avg_assiduite"].fillna(df["avg_assiduite"].mean())
df["coef_variation"] = df["coef_variation"].fillna(0)

X = df[features]

# ---- Scale features (K-Means is distance-based, scaling matters a lot) ----
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# ---- Run K-Means with 4 clusters, as specified ----
kmeans = KMeans(n_clusters=4, random_state=42, n_init=10)
df["cluster"] = kmeans.fit_predict(X_scaled)

# ---- Describe each cluster to help name/interpret them ----
print("=== Cluster sizes ===")
print(df["cluster"].value_counts().sort_index())
print()

print("=== Cluster profiles (mean values per cluster) ===")
cluster_summary = df.groupby("cluster")[features].mean()  
print(cluster_summary.to_string())
print()

def assign_label(row):
    gpi = row["gpi_mean"]
    volatility = row["coef_variation"]
    trend = row["gpi_slope_6m"]

    if gpi >= 65 and volatility < 0.2:
        return "Performants Stables"
    elif volatility >= 0.4:
        return "À Risque"  # high volatility is the strongest red flag, regardless of level
    elif trend < 0:
        return "Stables en Déclin"  # stable but heading the wrong way
    else:
        return "Instables à Potentiel"  # moderate level, some volatility, improving

cluster_summary["profile_label"] = cluster_summary.apply(assign_label, axis=1)
label_map = cluster_summary["profile_label"].to_dict()
df["profile_label"] = df["cluster"].map(label_map)

print("=== Cluster → Label mapping ===")
print(cluster_summary[["gpi_mean", "coef_variation", "gpi_slope_6m", "profile_label"]].to_string())
df["profile_label"] = df["cluster"].map(label_map)

print("=== Collaborators per profile ===")
print(df[["USR_MATRICULE", "profile_label", "gpi_mean", "coef_variation", "gpi_slope_6m"]].sort_values("profile_label").to_string(index=False))

df.to_csv("axe3_clusters.csv", index=False)
print("\nSaved: axe3_clusters.csv")