import pandas as pd
import numpy as np

df = pd.read_csv("axe2_trend_table.csv")

# ---- Define "at risk" label ----
declining_status = ["Baisse Critique", "Baisse Significative"]

df["at_risk"] = (
    (df["trend_status"].isin(declining_status)) |
    ((df["is_volatile"] == True) & (df["gpi_mean"] < 55))
).astype(int)

print("=== Class balance ===")
print(df["at_risk"].value_counts())
print(f"\nAt risk: {df['at_risk'].sum()} / {len(df)} ({df['at_risk'].mean()*100:.1f}%)")
print()

print("=== Collaborators flagged at_risk=1 ===")
print(df[df["at_risk"] == 1][["USR_MATRICULE", "trend_status", "is_volatile", "gpi_mean", "gpi_slope_6m"]].to_string(index=False))

df.to_csv("axe2_risk_table.csv", index=False)
print("\nSaved: axe2_risk_table.csv")