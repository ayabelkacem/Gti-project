import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split

rng = np.random.default_rng(42)

df = pd.read_csv("axe2_risk_table.csv")

features = ["gpi_slope_6m", "trend_fit_r2", "coef_variation", "gpi_mean", "gpi_std"]
target = "at_risk"

# Fill NaN R2/coef_variation (happens for perfectly flat GPI collaborators)
df["trend_fit_r2"] = df["trend_fit_r2"].fillna(0)
df["coef_variation"] = df["coef_variation"].fillna(0)

# ---- Split: stratified to preserve at_risk proportion in both sets ----
train_df, test_df = train_test_split(
    df, test_size=0.25, stratify=df[target], random_state=42
)

print(f"Train rows: {len(train_df)} (at_risk: {train_df[target].sum()})")
print(f"Test rows: {len(test_df)} (at_risk: {test_df[target].sum()})")

train_df.to_csv("train_axe2.csv", index=False)
test_df.to_csv("test_axe2.csv", index=False)

# ---- Data augmentation (noise injection) on TRAINING SET ONLY ----
train_df = train_df.reset_index(drop=True)
train_df["group_id"] = train_df.index
train_df["is_synthetic"] = False

n_synthetic_per_row = 3
noise_pct = 0.05

synthetic_rows = []
for idx, row in train_df.iterrows():
    for _ in range(n_synthetic_per_row):
        new_row = row.copy()
        for col in features:
            val = row[col]
            if pd.notna(val) and val != 0:
                noise = rng.normal(0, abs(val) * noise_pct)
                new_row[col] = val + noise
        # Label stays the SAME as the original row — we're not inventing a new class
        new_row["is_synthetic"] = True
        new_row["group_id"] = idx
        synthetic_rows.append(new_row)

synthetic_df = pd.DataFrame(synthetic_rows)
train_augmented = pd.concat([train_df, synthetic_df], ignore_index=True)
train_augmented.to_csv("train_axe2_augmented.csv", index=False)

print(f"\nOriginal training rows: {len(train_df)}")
print(f"Synthetic rows added: {len(synthetic_df)}")
print(f"Total augmented training rows: {len(train_augmented)}")
print(f"At risk in augmented set: {train_augmented[target].sum()} / {len(train_augmented)}")
print("\nSaved: train_axe2.csv, test_axe2.csv, train_axe2_augmented.csv")