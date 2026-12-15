import pandas as pd
from pathlib import Path


SOURCE_PATH = Path(r"c:\Users\LENOVO\Desktop\Projet Gti\results_cleaned.xlsx")
OUTPUT_PATH = Path(r"c:\Users\LENOVO\Desktop\Projet Gti\results_cleaned_with_gpi.xlsx")


def recalculate_gpi(input_path: Path, output_path: Path) -> pd.DataFrame:
    df = pd.read_excel(input_path, sheet_name="cleaned_data")

    # Formula used in the project: (ASSIDUITE + PROD + QUAL - DEPASS) / 4.
    # Missing terms are excluded from the average instead of being counted as 0.
    terms = [
        df["ASSIDUITE"],
        df["PROD"],
        df["QUAL"],
        -df["DEPASS"],
    ]

    numerator = pd.Series(0.0, index=df.index)
    count = pd.Series(0, index=df.index, dtype="int64")

    for series in terms:
        present = series.notna()
        numerator = numerator + series.fillna(0)
        count = count + present.astype(int)

    df["GPI"] = numerator / count.replace(0, pd.NA)

    summary = pd.DataFrame(
        [
            {"metric": "rows", "value": len(df)},
            {"metric": "gpi_non_null", "value": int(df["GPI"].notna().sum())},
            {"metric": "gpi_missing", "value": int(df["GPI"].isna().sum())},
            {"metric": "gpi_min", "value": float(df["GPI"].min(skipna=True))},
            {"metric": "gpi_max", "value": float(df["GPI"].max(skipna=True))},
            {"metric": "gpi_mean", "value": float(df["GPI"].mean(skipna=True))},
            {"metric": "gpi_median", "value": float(df["GPI"].median(skipna=True))},
        ]
    )

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="cleaned_data_with_gpi")
        summary.to_excel(writer, index=False, sheet_name="gpi_summary")

    return df


if __name__ == "__main__":
    result = recalculate_gpi(SOURCE_PATH, OUTPUT_PATH)
    print(f"SAVED {OUTPUT_PATH}")
    print(result[["USR_MATRICULE", "MOIS", "ANNEE", "QUAL", "PROD", "DEPASS", "GPI"]].head(10).to_string(index=False))