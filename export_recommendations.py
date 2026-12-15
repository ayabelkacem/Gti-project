import json
import pandas as pd

with open("axe4_recommendations.json", "r", encoding="utf-8") as f:
    data = json.load(f)

rows = []
for entry in data:
    matricule = entry["USR_MATRICULE"]
    score = entry["gpi_mean"]
    risque = entry["risk_probability"] * 100
    profil = entry["profile_label"]

    for reco in entry["recommandations"]:
        rows.append({
            "Matricule": matricule,
            "Score GPI": round(score, 1),
            "Probabilité de risque (%)": round(risque, 1),
            "Profil": profil,
            "Recommandation": reco["action"],
            "Justification": reco["raison"],
        })

df = pd.DataFrame(rows)
df = df.sort_values("Probabilité de risque (%)", ascending=False)

df.to_excel("recommandations_axe4.xlsx", index=False)
print(f"Export terminé : {len(df)} recommandations pour {df['Matricule'].nunique()} collaborateurs")
print("Fichier sauvegardé : recommandations_axe4.xlsx")