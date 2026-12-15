import pandas as pd
import json

risk_df = pd.read_csv("axe2_final_predictions.csv")
trend_df = pd.read_csv("axe2_trend_table.csv")
clusters_df = pd.read_csv("axe3_clusters.csv")
charge_df = pd.read_csv("charge_6m_par_collaborateur.csv")  # NEW: real charge data

df = risk_df.merge(trend_df, on="USR_MATRICULE", how="left", suffixes=("", "_trend"))
df = df.merge(clusters_df[["USR_MATRICULE", "profile_label", "gpi_mean", "coef_variation", "nb_retards"]],
              on="USR_MATRICULE", how="left", suffixes=("", "_cluster"))
df = df.merge(charge_df, on="USR_MATRICULE", how="left")  # NEW: adds charge_6m_moyenne column

def generate_recommendations(row, charge=None):
    """
    Combines score, trend, delays, volatility (and charge, once available)
    into a set of concrete, prioritized recommendations — mirroring the
    Ines Gharbi example style from the original spec.

    charge=None means the workload variable isn't available yet
    (pending portal access) — the engine works without it, and will
    automatically start using it once real values are passed in.
    """
    recos = []

    score = row["gpi_mean"]
    trend = row["gpi_slope_6m"]
    retards = row["nb_retards"]
    volatility = row["coef_variation"]
    risk_proba = row["risk_probability"]

    # ---- Rule 1: severe combined case — low score + declining trend + many delays ----
    if score < 55 and trend < -1.5 and retards >= 3:
        action = "Réduction de charge immédiate" if charge is not None else "Vérifier et réduire la charge de travail"
        recos.append({
            "action": action,
            "raison": f"Score faible ({score:.1f}%), tendance en baisse ({trend:.2f} pts/mois), {retards} mois avec retard"
        })
        recos.append({
            "action": "Coaching hebdomadaire",
            "raison": "Combinaison critique de baisse de performance et de surcharge de délais"
        })
        recos.append({
            "action": "Révision du planning de sprint",
            "raison": f"{retards} retards détectés sur la période observée"
        })

    # ---- Rule 2: declining trend, but delays not yet excessive ----
    elif trend < -1.5 and retards < 3:
        recos.append({
            "action": "Suivi rapproché",
            "raison": f"Tendance en baisse constante ({trend:.2f} pts/mois)"
        })
        recos.append({
            "action": "Entretien individuel pour identifier la cause",
            "raison": "Déclin non expliqué par les retards seuls"
        })

   # ---- Rule 3: high volatility, regardless of trend direction ----
    if volatility >= 0.4:
        recos.append({
            "action": "Stabilisation du rythme de travail",
            "raison": f"Forte volatilité détectée (coefficient de variation {volatility:.2f})"
        })
        # Escalate if volatility AND risk are both very high
        if risk_proba >= 0.85:
            recos.append({
                "action": "Entretien individuel prioritaire",
                "raison": f"Volatilité élevée combinée à une probabilité de risque très forte ({risk_proba*100:.1f}%)"
            })

    # ---- Rule 4: good performer, positive trend ----
    if score >= 65 and trend > 0.5 and volatility < 0.2:
        recos.append({
            "action": "Missions stratégiques / valorisation",
            "raison": f"Performance élevée et stable ({score:.1f}%), tendance positive"
        })

    # ---- Rule 5: model flags at-risk (>=0.5, matching the classifier's own threshold), not otherwise covered ----
    if risk_proba >= 0.5 and not recos:
        recos.append({
            "action": "Examen managérial recommandé",
            "raison": f"Probabilité de risque élevée selon le modèle ({risk_proba*100:.1f}%), sans facteur dominant unique identifié"
        })

    # ---- Placeholder: charge-based rule (activates automatically once available) ----
    # ---- Charge-based rule (now using real data) ----
    if charge is not None:
        if charge >= 90:
            if risk_proba >= 0.3:
                label = "Réduction de charge prioritaire"
            else:
                label = "Signal opérationnel : surcharge détectée"
            recos.append({
                "action": label,
                "raison": f"Charge de travail à {charge:.0f}%, au-dessus du seuil recommandé (signal indépendant du modèle de risque de performance)"
            })
    if not recos:
        recos.append({
            "action": "Aucune action requise",
            "raison": "Profil stable, aucun signal de risque significatif"
        })

    return recos


# ---- Apply to every collaborator ----
results = []
for _, row in df.iterrows():
    charge_val = row["charge_6m_moyenne"] if pd.notna(row["charge_6m_moyenne"]) else None
    recos = generate_recommendations(row, charge=charge_val)  # real charge now used
    results.append({
        "USR_MATRICULE": row["USR_MATRICULE"],
        "gpi_mean": row["gpi_mean"],
        "gpi_slope_6m": row["gpi_slope_6m"],
        "risk_probability": row["risk_probability"],
        "profile_label": row["profile_label"],
        "recommandations": recos
    })

# ---- Print a readable summary ----
for r in results:
    print(f"\n=== {r['USR_MATRICULE']} (score={r['gpi_mean']:.1f}, risque={r['risk_probability']*100:.1f}%, profil={r['profile_label']}) ===")
    for reco in r["recommandations"]:
        print(f"  → {reco['action']}")
        print(f"     Déclenché par : {reco['raison']}")

# ---- Save as JSON (preserves the list structure per collaborator) ----
with open("axe4_recommendations.json", "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print("\n\nSaved: axe4_recommendations.json")