import pandas as pd
from pathlib import Path


SRC = Path(r"c:\Users\LENOVO\Desktop\Projet Gti\results.xlsx")
CLEANED = Path(r"c:\Users\LENOVO\Desktop\Projet Gti\results_cleaned.xlsx")


BOUNDS = {
    "ASSIDUITE": (0, 120),
    "PROD": (0, 120),
    "QUAL": (-300, 100),
    "DEPASS": (-100, 100),
}


def apply_bounds(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    out_counts = {}
    for col, (low, high) in BOUNDS.items():
        if col in df.columns:
            s = pd.to_numeric(df[col], errors="coerce")
            mask = ~s.between(low, high)
            out_counts[col] = int(mask.sum())
            s[mask] = pd.NA
            df[col] = s
        else:
            out_counts[col] = None
    return df, out_counts

def run():
    df = pd.read_excel(SRC)
    summary = {}
    summary["rows"] = len(df)
    summary["unique_users"] = int(df["USR_MATRICULE"].nunique()) if "USR_MATRICULE" in df.columns else None

    dup_count = df.duplicated().sum()
    summary["duplicate_rows"] = int(dup_count)

    # Missing essential columns
    for required in ["MOIS", "ANNEE"]:
        summary[f"missing_{required}"] = int(df[required].isna().sum()) if required in df.columns else None

    cleaned, out_counts = apply_bounds(df)
    for k, v in out_counts.items():
        summary[f"out_of_bounds_{k}"] = v

    # Per-user month coverage (min,max,count)
    if "USR_MATRICULE" in df.columns and "MOIS" in df.columns and "ANNEE" in df.columns:
        grp = df.groupby("USR_MATRICULE").agg(months_present=("MOIS", lambda s: s.nunique()))
        summary["users_with_<3_months"] = int((grp["months_present"] < 3).sum())
    else:
        summary["users_with_<3_months"] = None

    # Save cleaned data and QC summary
    qc = pd.DataFrame([summary])

    with pd.ExcelWriter(CLEANED, engine="openpyxl") as writer:
        cleaned.to_excel(writer, index=False, sheet_name="cleaned_data")
        qc.to_excel(writer, index=False, sheet_name="qc_summary")

    print(f"WROTE {CLEANED}\nQC summary:\n{qc.to_string(index=False)}")


if __name__ == "__main__":
    run()
