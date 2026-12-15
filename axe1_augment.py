import pandas as pd
import numpy as np

rng = np.random.default_rng(42)

train = pd.read_csv("train_axe1.csv")

features_to_noise = ["avg_gpi_3m", "avg_prod_3m", "qual_stability_std_3m", "current_gpi"]
target = "target_gpi_next_month"

n_synthetic_per_row = 3
noise_pct = 0.05

train = train.reset_index(drop=True)
train["group_id"] = train.index  # each real row gets a unique group id
train["is_synthetic"] = False

synthetic_rows = []

for idx, row in train.iterrows():
    for _ in range(n_synthetic_per_row):
        new_row = row.copy()
        for col in features_to_noise:
            val = row[col]
            if pd.notna(val) and val != 0:
                noise = rng.normal(0, abs(val) * noise_pct)
                new_row[col] = val + noise
        if pd.notna(row[target]) and row[target] != 0:
            noise_t = rng.normal(0, abs(row[target]) * noise_pct)
            new_row[target] = row[target] + noise_t
        new_row["is_synthetic"] = True
        new_row["group_id"] = idx  # SAME group_id as its real parent row
        synthetic_rows.append(new_row)

synthetic_df = pd.DataFrame(synthetic_rows)
augmented_train = pd.concat([train, synthetic_df], ignore_index=True)
augmented_train.to_csv("train_axe1_augmented.csv", index=False)

print(f"Original training rows: {len(train)}")
print(f"Synthetic rows added: {len(synthetic_df)}")
print(f"Total augmented training rows: {len(augmented_train)}")
print(f"Unique groups: {augmented_train['group_id'].nunique()}")
print("\nSaved: train_axe1_augmented.csv (now with group_id column)")