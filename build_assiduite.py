"""
Build monthly presence (assiduité) per collaborator from raw fingerprint logs.

Source : INTRANET_GTI_TEST_ASSIDUITE_GTI.csv (headerless)
Columns: [log_id, timestamp, matricule, nom, ?, code, ENTREE/SORTIE, device, status, ?]

Output : assiduite_mensuelle.csv
         USR_MATRICULE, ANNEE, MOIS, jours_presents, jours_ouvrables, taux_presence
         taux_presence = distinct days with at least one check-in / working days
         (Mon-Fri) in that month, expressed as a percentage.
"""
import pandas as pd

SRC = "INTRANET_GTI_TEST_ASSIDUITE_GTI.csv"
OUT = "assiduite_mensuelle.csv"


def working_days(year, month):
    """Count Mon-Fri days in a given month."""
    days = pd.date_range(f"{year}-{month:02d}-01", periods=31, freq="D")
    days = days[days.month == month]
    return int((days.dayofweek < 5).sum())


def main():
    df = pd.read_csv(
        SRC,
        header=None,
        names=["id", "ts", "matricule", "nom", "u4", "code",
               "direction", "device", "status", "u9"],
        low_memory=False,
    )
    df["dt"] = pd.to_datetime(df["ts"], errors="coerce")
    df = df.dropna(subset=["dt"])
    # Only successful check-ins count as "present".
    df = df[(df["direction"] == "ENTREE") & (df["status"] == "Success")]
    df["matricule"] = pd.to_numeric(df["matricule"], errors="coerce")
    df = df.dropna(subset=["matricule"])
    df["matricule"] = df["matricule"].astype(int)

    # One row per (person, day) present.
    df["date"] = df["dt"].dt.normalize()
    present_days = df.groupby(["matricule", "date"]).size().reset_index()
    present_days["ANNEE"] = present_days["date"].dt.year
    present_days["MOIS"] = present_days["date"].dt.month

    grouped = present_days.groupby(["matricule", "ANNEE", "MOIS"])["date"].nunique()
    rows = []
    for (mat, y, m), jours in grouped.items():
        ouv = working_days(y, m)
        rows.append({
            "USR_MATRICULE": mat,
            "ANNEE": int(y),
            "MOIS": int(m),
            "jours_presents": int(jours),
            "jours_ouvrables": ouv,
            "taux_presence": round(jours / ouv * 100, 1) if ouv else None,
        })

    out = pd.DataFrame(rows).sort_values(["USR_MATRICULE", "ANNEE", "MOIS"])
    out.to_csv(OUT, index=False)
    print(f"Sauvegardé : {OUT} ({len(out)} lignes, {out['USR_MATRICULE'].nunique()} collaborateurs)")
    print(out.head(20))


if __name__ == "__main__":
    main()