import pandas as pd

df = pd.read_csv("axe2_trend_table.csv")

action_map = {
    "Baisse Critique": "Intervention urgente (< 48h)",
    "Baisse Significative": "Surveillance rapprochée",
    "Baisse Modérée": "Attention recommandée",
    "Stable": "Performance maintenue",
    "Progression": "Valoriser / missions stratégiques",
}

df["action_recommandee"] = df["trend_status"].map(action_map)

print(df[["USR_MATRICULE", "trend_status", "action_recommandee"]].to_string(index=False))

df.to_csv("axe2_trend_table.csv", index=False)
print("\nUpdated and saved: axe2_trend_table.csv (now includes action_recommandee)")