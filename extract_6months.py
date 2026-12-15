import pandas as pd
from pathlib import Path

SRC = Path(r"c:\Users\LENOVO\Desktop\Projet Gti\results_cleaned_with_gpi.xlsx")
OUT = Path(r"c:\Users\LENOVO\Desktop\Projet Gti\results_6months.xlsx")


def main():
    df = pd.read_excel(SRC, sheet_name="cleaned_data_with_gpi")
    
    # coerce to numeric
    df['ANNEE'] = pd.to_numeric(df['ANNEE'], errors='coerce')
    df['MOIS'] = pd.to_numeric(df['MOIS'], errors='coerce')
    
    # filter Sep 2025 - Feb 2026
    # months: (2025, 9-12) and (2026, 1-2)
    mask = (
        ((df['ANNEE'] == 2025) & (df['MOIS'] >= 9)) |
        ((df['ANNEE'] == 2026) & (df['MOIS'] <= 2))
    )
    
    filtered = df[mask].copy()

    # SCORE is kept in the archive/raw lineage only; the working dataset uses GPI.
    working_cols = [
        "USR_MATRICULE",
        "ASSIDUITE",
        "PROD",
        "QUAL",
        "DEPASS",
        "MOIS",
        "ANNEE",
        "GPI",
    ]
    filtered = filtered[working_cols]
    
    print(f"original rows: {len(df)}")
    print(f"filtered rows: {len(filtered)}")
    print(f"unique_users: {int(filtered['USR_MATRICULE'].nunique())}")
    
    # save
    with pd.ExcelWriter(OUT, engine='openpyxl') as writer:
        filtered.to_excel(writer, index=False, sheet_name='data_6m')
    
    print(f"SAVED {OUT}")


if __name__ == '__main__':
    main()
