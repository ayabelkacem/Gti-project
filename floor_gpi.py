import pandas as pd

# Load your cleaned base dataset (the one with GPI already calculated)
df = pd.read_csv("dataset_final_40_full_history.csv")

# Check how many rows are affected before flooring
negative_count = (df["GPI"] < 0).sum()
print(f"Rows with negative GPI before flooring: {negative_count}")
print(df[df["GPI"] < 0][["USR_MATRICULE", "GPI"]])

# Floor GPI at 0 — a performance score can't sensibly be negative
df["GPI"] = df["GPI"].clip(lower=0)

# Confirm the fix
print(f"\nRows with negative GPI after flooring: {(df['GPI'] < 0).sum()}")

# Save as a new file so you keep the original for traceability
df.to_csv("dataset_final_40_full_history_floored.csv", index=False)
print("\nSaved: dataset_final_40_full_history_floored.csv")