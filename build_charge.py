import pandas as pd

# Load the raw allocation file (no header row in the source file)
df = pd.read_csv("INTRANET_GTI_TEST_ALLOCATION_RESSOURCE.csv", header=None)
df.columns = ["id", "USR_MATRICULE", "allocation_pct", "project_id",
              "date_debut", "date_fin", "col6", "col7", "created_at", "updated_at"]

df["date_debut"] = pd.to_datetime(df["date_debut"])
df["ANNEE"] = df["date_debut"].dt.year
df["MOIS"] = df["date_debut"].dt.month

# Filter to your actual 6-month analysis window
mask = (df["date_debut"] >= "2025-09-01") & (df["date_debut"] <= "2026-02-28")
df = df[mask]

# Aggregate: average weekly charge per collaborator per month
# (if a person has multiple project rows in the same week, they get summed first,
#  since charge across simultaneous projects should add up)
weekly_sum = df.groupby(["USR_MATRICULE", "ANNEE", "MOIS", "date_debut"])["allocation_pct"].sum().reset_index()
monthly_charge = weekly_sum.groupby(["USR_MATRICULE", "ANNEE", "MOIS"])["allocation_pct"].mean().reset_index()
monthly_charge = monthly_charge.rename(columns={"allocation_pct": "charge_moyenne"})

print(f"Collaborateurs couverts : {monthly_charge['USR_MATRICULE'].nunique()}")
print(monthly_charge.head(20))

monthly_charge.to_csv("charge_mensuelle.csv", index=False)
print("\nSauvegardé : charge_mensuelle.csv")

# ---- Also compute a single 6-month average per collaborator, for the recommendation engine ----
charge_6m = monthly_charge.groupby("USR_MATRICULE")["charge_moyenne"].mean().reset_index()
charge_6m = charge_6m.rename(columns={"charge_moyenne": "charge_6m_moyenne"})
charge_6m.to_csv("charge_6m_par_collaborateur.csv", index=False)
print("Sauvegardé : charge_6m_par_collaborateur.csv")
print(charge_6m.describe())