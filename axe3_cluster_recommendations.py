import pandas as pd

df = pd.read_csv("axe3_clusters.csv")

cluster_action_map = {
    "Performants Stables": "Missions stratégiques / valorisation",
    "Instables à Potentiel": "Stabilisation du rythme de travail, accompagnement ciblé",
    "Stables en Déclin": "Suivi rapproché malgré l'apparente stabilité, investiguer la cause du déclin",
    "À Risque": "Plan d'amélioration urgent, intervention managériale",
}

df["action_recommandee_cluster"] = df["profile_label"].map(cluster_action_map)

print(df[["USR_MATRICULE", "profile_label", "action_recommandee_cluster"]].to_string(index=False))

df.to_csv("axe3_clusters.csv", index=False)
print("\nSauvegardé : axe3_clusters.csv (avec action_recommandee_cluster)")