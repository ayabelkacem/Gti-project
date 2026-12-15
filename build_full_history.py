import pandas as pd
from pathlib import Path

SRC = Path(r"c:\Users\LENOVO\Desktop\Projet Gti\dataset_final.csv")
OUT = Path(r"c:\Users\LENOVO\Desktop\Projet Gti\dataset_final_40_full_history.csv")


def main():
    df = pd.read_csv(SRC)

    counts = df.groupby("USR_MATRICULE").apply(
        lambda g: g[["ANNEE", "MOIS"]].drop_duplicates().shape[0]
    )
    keep_ids = counts[counts == 6].index

    filtered = df[df["USR_MATRICULE"].isin(keep_ids)].copy()
    filtered = filtered.sort_values(["USR_MATRICULE", "ANNEE", "MOIS"]).reset_index(drop=True)
    filtered.to_csv(OUT, index=False, encoding="utf-8-sig")

    coverage = filtered.groupby("USR_MATRICULE").apply(
        lambda g: g[["ANNEE", "MOIS"]].drop_duplicates().shape[0]
    )

    print(f"WROTE {OUT}")
    print(f"rows={len(filtered)}")
    print(f"unique_users={filtered['USR_MATRICULE'].nunique()}")
    print("month_coverage=")
    print(coverage.value_counts().sort_index().to_string())


if __name__ == "__main__":
    main()
