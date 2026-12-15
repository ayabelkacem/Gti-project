import pandas as pd

zscore_df = pd.read_csv("axe3_anomalies.csv")
iso_df = pd.read_csv("axe3_anomalies_isolation_forest.csv")

def build_recommendation(row, indicator_col="indicator", direction_col="direction"):
    indicator = row.get(indicator_col, None)
    direction = row.get(direction_col, None)

    if indicator == "QUAL" and direction == "baisse":
        return "Investiguer la cause de la baisse de qualité, entretien individuel recommandé"
    elif indicator == "DEPASS" and direction == "hausse":
        return "Vérifier la charge de travail et les délais, ajuster le planning si nécessaire"
    elif indicator == "PROD":
        return "Vérifier la disponibilité de tâches assignées, clarifier les objectifs"
    else:
        return "Anomalie détectée dans la combinaison des indicateurs, examen manuel recommandé"

# ---- Z-score anomalies (have indicator + direction columns) ----
zscore_df["action_recommandee"] = zscore_df.apply(build_recommendation, axis=1)
zscore_df.to_csv("axe3_anomalies.csv", index=False)

# ---- Isolation Forest anomalies (no single indicator/direction, since it's joint) ----
iso_df["action_recommandee"] = "Anomalie détectée dans la combinaison qualité/retards, examen manuel recommandé"
iso_df.to_csv("axe3_anomalies_isolation_forest.csv", index=False)

print("=== Z-score anomalies with recommendations ===")
print(zscore_df[["USR_MATRICULE", "indicator", "direction", "action_recommandee"]].to_string(index=False))
print()
print("=== Isolation Forest anomalies with recommendations ===")
print(iso_df[["USR_MATRICULE", "QUAL", "DEPASS", "action_recommandee"]].to_string(index=False))

print("\nSauvegardé : axe3_anomalies.csv et axe3_anomalies_isolation_forest.csv (avec recommandations)")