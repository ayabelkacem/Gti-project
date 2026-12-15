import os
import re
import shutil
import hashlib
from fastapi import FastAPI, HTTPException, Depends, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import pandas as pd
import json
import oracledb
from pydantic import BaseModel
from typing import Optional, List
from backend.db_config import get_db_config
from backend.live_db import router as live_router
app = FastAPI(title="Portail Performance API")
app.include_router(live_router)
USE_LIVE_DB = os.environ.get("USE_LIVE_DB", "false").lower() == "true"
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

UPLOADS_DIR = os.path.join(DATA_DIR, "uploads", "photos")
os.makedirs(UPLOADS_DIR, exist_ok=True)

# Serve uploaded profile photos at /uploads (public static files).
app.mount("/uploads", StaticFiles(directory=os.path.join(DATA_DIR, "uploads")), name="uploads")

# ============================================================
# EMPLOYEE ID FORMATTING — <matricule>-<Name>
# ============================================================
# Names come from a local cache (employee_names.csv), built by running
# export_employee_names.py once while on-site with Oracle access. This
# keeps the ID format identical whether or not Oracle is reachable, and
# avoids touching every call site that uses format_employee_id().
# Re-run export_employee_names.py whenever you're back on-site and want
# to refresh names (new hires, name changes, etc.).

def load_employee_names():
    """Cached matricule -> name lookup. Empty dict if the cache doesn't exist yet."""
    try:
        names_df = pd.read_csv(os.path.join(DATA_DIR, "employee_names.csv"))
        return dict(zip(names_df["USR_MATRICULE"], names_df["USR_NOMPRENOM"]))
    except FileNotFoundError:
        return {}

_EMPLOYEE_NAMES = load_employee_names()

def format_employee_id(matricule):
    """
    <matricule>-<Name> when the name is cached (spaces -> hyphens),
    otherwise falls back to plain <matricule> if the cache is missing
    that matricule or hasn't been built yet.
    """
    name = None
    try:
        name = _EMPLOYEE_NAMES.get(int(matricule))
    except (TypeError, ValueError):
        # Non-numeric matricules exist in UTILISATEUR (e.g. 'AUTO' placeholders);
        # they simply have no cached name.
        pass
    if not name or pd.isna(name):
        return f"{matricule}"
    slug = re.sub(r"\s+", "-", str(name).strip())
    return f"{matricule}-{slug}"

# ============================================================
# DEPARTMENT NAME LOOKUP — code -> label from RHNOM (CNOM='050')
# ============================================================
# Same caching pattern as employee names: built once via
# export_department_names.py while on-site, so department names show up
# correctly even off-site rather than needing a live Oracle join per request.

def load_department_names():
    """Cached department code -> label lookup. Empty dict if the cache doesn't exist yet."""
    try:
        dept_df = pd.read_csv(os.path.join(DATA_DIR, "department_names.csv"))
        return dict(zip(dept_df["IDNOM"].astype(str), dept_df["LIB1"]))
    except FileNotFoundError:
        return {}

_DEPARTMENT_NAMES = load_department_names()

def format_department(code):
    """
    Real department label (e.g. 'Opérations') if the code is cached,
    otherwise falls back to the raw code as a string, or '—' if there's
    no code at all (None/NaN).
    """
    if code is None or (isinstance(code, float) and pd.isna(code)):
        return "—"
    name = _DEPARTMENT_NAMES.get(str(code).strip())
    return name if name else str(code)

# ============================================================
# MONTHLY HISTORY SERIES — feeds the collaborator-detail charts
# ============================================================
# Built once from local CSVs so the detail page charts work even when
# Oracle is unreachable, same offline-cache pattern as names/departments.

def _load_monthly_series(csv_name, value_col):
    """matricule -> last-6-months [{label, value}] series sorted chronologically."""
    try:
        hist_df = pd.read_csv(os.path.join(DATA_DIR, csv_name))
    except FileNotFoundError:
        return {}
    series = {}
    for matricule, grp in hist_df.groupby("USR_MATRICULE"):
        grp = grp.sort_values(["ANNEE", "MOIS"]).tail(6)
        points = []
        for mois, annee, val in zip(grp["MOIS"], grp["ANNEE"], grp[value_col]):
            if pd.isna(val):
                continue
            points.append({
                "label": f"{int(mois):02d}/{int(annee)}",
                "value": round(float(val), 1),
            })
        try:
            series[int(matricule)] = points
        except (ValueError, TypeError):
            continue
    return series

_GPI_HISTORY = _load_monthly_series("dataset_final_40_full_history.csv", "GPI")
_CHARGE_HISTORY = _load_monthly_series("charge_mensuelle.csv", "charge_moyenne")
_ASSIDUITE_HISTORY = _load_monthly_series("assiduite_mensuelle.csv", "taux_presence")

# ============================================================
# MODELS
# ============================================================

class ManagerLogin(BaseModel):
    matricule: str
    password: str

class PasswordChangePayload(BaseModel):
    current_password: str
    new_password: str

class CollaboratorCreate(BaseModel):
    USR_MATRICULE: int
    name: str
    email: Optional[str] = None
    department: Optional[str] = None

class CollaboratorUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    department: Optional[str] = None

class SettingsPayload(BaseModel):
    email_notifications: bool
    slack_notifications: bool
    weekly_report: bool

# ============================================================
# SESSION MANAGEMENT
# ============================================================

_current_manager = None

def get_current_manager():
    global _current_manager
    if _current_manager is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return _current_manager

# ============================================================
# PASSWORD STORE — local JSON file mapping matricule -> SHA-256 hash.
# Every matricule defaults to password "1" until changed via
# PUT /api/profile/password. Simple by design: no separate
# credentials table exists in the Oracle schema for this.
# ============================================================

PASSWORDS_FILE = os.path.join(DATA_DIR, "manager_passwords.json")
DEFAULT_PASSWORD_HASH = hashlib.sha256(b"1").hexdigest()

def _hash_password(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

def _load_passwords() -> dict:
    if not os.path.exists(PASSWORDS_FILE):
        return {}
    with open(PASSWORDS_FILE, encoding="utf-8") as f:
        return json.load(f)

def _get_password_hash(matricule: int) -> str:
    return _load_passwords().get(str(matricule), DEFAULT_PASSWORD_HASH)

def _set_password_hash(matricule: int, new_hash: str):
    passwords = _load_passwords()
    passwords[str(matricule)] = new_hash
    with open(PASSWORDS_FILE, "w", encoding="utf-8") as f:
        json.dump(passwords, f)

def _photo_url_for(matricule: int):
    for ext in (".jpg", ".jpeg", ".png", ".gif", ".webp"):
        if os.path.exists(os.path.join(UPLOADS_DIR, f"{matricule}{ext}")):
            return f"/uploads/photos/{matricule}{ext}"
    return None

def is_manager(matricule: int) -> bool:
    """
    A matricule counts as a manager if at least one other employee's
    MAT_SUP (in HIERARCHIE) points to them — i.e. someone reports to them.
    Confirmed against a real export: 25 distinct matricules across 275 rows
    satisfy this. Table/column names confirmed via all_tab_columns; bound
    as a string to match the same convention as USR_MATRICULE (which is
    VARCHAR2 and contains non-numeric rows like 'AUTO') — switch to an int
    bind if MATRICULE/MAT_SUP turn out to actually be NUMBER columns.
    """
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT COUNT(*) FROM HIERARCHIE WHERE MAT_SUP = :matricule",
            {"matricule": str(matricule)},
        )
        return cursor.fetchone()[0] > 0
    finally:
        conn.close()

@app.post("/api/login")
def manager_login(login: ManagerLogin):
    """Authenticate against UTILISATEUR by matricule + local password store, start session."""
    global _current_manager

    try:
        matricule = int(login.matricule)
    except ValueError:
        raise HTTPException(status_code=401, detail="Identifiant invalide")

    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT USR_MATRICULE, USR_NOMPRENOM, DEPARTEMENT, FLG_SUSPENDU
            FROM UTILISATEUR
            WHERE USR_MATRICULE = :matricule
            """,
            # bound as a string on purpose — USR_MATRICULE is VARCHAR2 and
            # contains non-numeric rows (e.g. 'AUTO'); binding an int forces
            # Oracle to implicitly convert the whole column to NUMBER during
            # the scan, which throws ORA-01722 the moment it hits 'AUTO'.
            {"matricule": str(matricule)},
        )
        row = cursor.fetchone()
    finally:
        conn.close()

    if row is None:
        raise HTTPException(status_code=401, detail="Identifiant invalide")

    cols = ["USR_MATRICULE", "USR_NOMPRENOM", "DEPARTEMENT", "FLG_SUSPENDU"]
    user = dict(zip(cols, row))

    # NOTE: confirm FLG_SUSPENDU is numeric (1/0) — same open question flagged
    # elsewhere in this file for the enriched collaborators endpoint.
    if user.get("FLG_SUSPENDU") == 1:
        raise HTTPException(status_code=403, detail="Ce compte est désactivé")

    if _hash_password(login.password) != _get_password_hash(matricule):
        raise HTTPException(status_code=401, detail="Mot de passe incorrect")

    if not is_manager(matricule):
        raise HTTPException(status_code=403, detail="Ce compte n'a pas de droits manager")

    _current_manager = {
        "matricule": matricule,
        "full_name": user.get("USR_NOMPRENOM") or "—",
        "department": format_department(user.get("DEPARTEMENT")),
    }
    return {"status": "success", "message": "Connexion réussie", "manager": _current_manager}

# ============================================================
# DATABASE CONNECTION
# ============================================================

_thick_mode_initialized = False

def get_db_connection():
    global _thick_mode_initialized
    if not _thick_mode_initialized:
        oracledb.init_oracle_client(lib_dir=r"C:\oracle\instantclient_21_x\instantclient_23_26")
        _thick_mode_initialized = True

    db_host, db_port, db_service, db_user, db_password = get_db_config()
    dsn = oracledb.makedsn(db_host, db_port, service_name=db_service)
    conn = oracledb.connect(user=db_user, password=db_password, dsn=dsn)
    return conn

# ============================================================
# DATA LOADING — swappable between local CSVs and live database
# ============================================================

def load_master_data():
    """Load collaborator data from CSV files with all axes"""
    clusters = pd.read_csv(os.path.join(DATA_DIR, "axe3_clusters.csv"))
    trend = pd.read_csv(os.path.join(DATA_DIR, "axe2_trend_table.csv"))
    predictions = pd.read_csv(os.path.join(DATA_DIR, "axe2_final_predictions.csv"))

    master = clusters.merge(
        trend[["USR_MATRICULE", "action_recommandee"]],
        on="USR_MATRICULE", how="left"
    )

    master = master.merge(
        predictions[["USR_MATRICULE", "risk_probability", "predicted_risk"]],
        on="USR_MATRICULE", how="left"
    )
    return master

def load_predictions():
    """Load predictions from axe2"""
    return pd.read_csv(os.path.join(DATA_DIR, "axe2_final_predictions.csv"))

def load_anomalies():
    """Load anomalies detection"""
    try:
        return pd.read_csv(os.path.join(DATA_DIR, "axe3_anomalies.csv"))
    except FileNotFoundError:
        return pd.DataFrame()

def load_isolation_forest():
    """Load Isolation Forest anomalies"""
    try:
        return pd.read_csv(os.path.join(DATA_DIR, "axe3_anomalies_isolation_forest.csv"))
    except FileNotFoundError:
        return pd.DataFrame()

def load_recommendations():
    """Load recommendations for collaborators"""
    with open(os.path.join(DATA_DIR, "axe4_recommendations.json"), "r", encoding="utf-8") as f:
        return json.load(f)

def load_trend_table():
    """Load Axe 2 trend table (source of action_recommandee / risk bucketing)"""
    return pd.read_csv(os.path.join(DATA_DIR, "axe2_trend_table.csv"))

def load_shap_axe1():
    """Load Axe 4 SHAP explanations for the Axe 1 model"""
    try:
        return pd.read_csv(os.path.join(DATA_DIR, "axe4_shap_axe1_explanations.csv"))
    except FileNotFoundError:
        return pd.DataFrame()

def load_axe1_metrics():
    """Load Axe 1 model metrics (MAE/RMSE, train/test sizes)"""
    with open(os.path.join(DATA_DIR, "axe1_metrics.json"), "r", encoding="utf-8") as f:
        return json.load(f)

def load_axe2_summary():
    """Load Axe 2 model summary (accuracy/roc_auc for original + augmented)"""
    with open(os.path.join(DATA_DIR, "axe2_final_summary.json"), "r", encoding="utf-8") as f:
        return json.load(f)

def load_charge_data():
    """Load average 6-month workload/charge per collaborator"""
    try:
        return pd.read_csv(os.path.join(DATA_DIR, "charge_6m_par_collaborateur.csv"))
    except FileNotFoundError:
        return pd.DataFrame()
# ============================================================
# PUBLIC LANDING STATS — no auth needed (read-only aggregates over the ML outputs,
# used by the public landing page before login). Same file sources as /api/overview
# and /api/analytics, so the numbers match the dashboard.)
# ============================================================
def _load_or_default(path, default):
    """Read a small JSON settings/profile file, creating it with defaults on first use."""
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(default, f)
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)

SETTINGS_FILE = os.path.join(DATA_DIR, "settings.json")

# action_recommandee -> risk bucket. Derived from Axe 2 trend output since
# axe3_clusters.csv (profile_label/at_risk) isn't wired yet.
RISK_BUCKET_MAP = {
    "Intervention urgente (< 48h)": "high",
    "Surveillance rapprochée": "medium",
    "Attention recommandée": "medium",
    "Performance maintenue": "low",
    "Valoriser / missions stratégiques": "low",
}

# ============================================================
# AUTH ROUTES
# ============================================================

@app.post("/api/auth/logout")
def logout(manager = Depends(get_current_manager)):
    """Manager logout"""
    global _current_manager
    _current_manager = None
    return {"status": "success"}

@app.get("/api/auth/me")
def get_current_user(manager = Depends(get_current_manager)):
    """Get current manager info"""
    return manager

# ============================================================
# COLLABORATORS ENDPOINTS
# ============================================================

@app.get("/api/collaborateurs")
def get_collaborateurs(manager = Depends(get_current_manager)):
    """Get all collaborators"""
    df = load_master_data()
    df = df.fillna("")
    df["USR_MATRICULE"] = df["USR_MATRICULE"].apply(lambda x: format_employee_id(int(x)) if pd.notna(x) and x != "" else x)
    return df.to_dict(orient="records")

@app.get("/api/collaborateurs/top-bottom")
def get_top_bottom_collaborateurs(manager = Depends(get_current_manager)):
    """Get top 10 and bottom 10 collaborators by GPI score"""
    df = load_master_data()
    df_sorted = df.sort_values("gpi_mean", ascending=False)

    top_10 = df_sorted.head(10).fillna("").to_dict(orient="records")
    bottom_10 = df_sorted.tail(10).fillna("").to_dict(orient="records")

    for item in top_10 + bottom_10:
        if "USR_MATRICULE" in item and item["USR_MATRICULE"] != "":
            item["USR_MATRICULE"] = format_employee_id(int(item["USR_MATRICULE"]))

    return {
        "top_10": top_10,
        "bottom_10": bottom_10
    }

@app.get("/api/collaborateur/{matricule}")
def get_collaborateur(matricule: int, manager = Depends(get_current_manager)):
    """Get detailed info for one collaborator"""
    df = load_master_data()
    row = df[df["USR_MATRICULE"] == matricule]

    if row.empty:
        raise HTTPException(status_code=404, detail="Collaborateur non trouvé")

    data = row.iloc[0].fillna("").to_dict()

    if "USR_MATRICULE" in data and data["USR_MATRICULE"] != "":
        data["USR_MATRICULE"] = format_employee_id(int(data["USR_MATRICULE"]))

    # Monthly series for the detail-page charts (Historique GPI / Charge /
    # Présence). Empty list -> frontend shows the "not enough data" message.
    data["gpi_history"] = _GPI_HISTORY.get(matricule, [])
    data["charge_history"] = _CHARGE_HISTORY.get(matricule, [])
    data["assiduite_history"] = _ASSIDUITE_HISTORY.get(matricule, [])

    try:
        recos = load_recommendations()
        person_recos = next((r.get("recommandations", []) for r in recos if r["USR_MATRICULE"] == matricule), [])
        data["recommandations"] = person_recos
    except:
        data["recommandations"] = []

    return data

@app.get("/api/collaborateurs/enriched")
def get_collaborateurs_enriched(manager = Depends(get_current_manager)):
    """The 40 analyzed collaborators (CSV master data) enriched with
    real-Oracle info (name/department/active-status).

    The CSV stays the source of the ROW LIST so the table keeps its fixed
    number of employees; Oracle only fills identity + live status fields.
    """
    df = load_master_data()
    df = df.fillna("")

    # Anomaly flags: which matricules are flagged by each detection method.
    # A collaborator "has an anomaly" when flagged by the z-score method and/or
    # the Isolation-Forest method (used by the Anomalies page filters).
    zscore = load_anomalies()
    forest = load_isolation_forest()
    zscore_matricules = set(zscore["USR_MATRICULE"]) if not zscore.empty else set()
    forest_matricules = set(forest["USR_MATRICULE"]) if not forest.empty else set()

    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT USR_MATRICULE, USR_NOMPRENOM, DEPARTEMENT, FLG_SUSPENDU
            FROM UTILISATEUR
        """)
        cols = [d[0] for d in cursor.description]
        oracle_rows = [dict(zip(cols, row)) for row in cursor.fetchall()]
    finally:
        conn.close()

    oracle_by_matricule = {}
    for r in oracle_rows:
        try:
            oracle_by_matricule[int(r["USR_MATRICULE"])] = r
        except (ValueError, TypeError):
            continue  # skip non-numeric matricules like 'AUTO' (system/placeholder accounts)

    result = []
    for _, row in df.iterrows():
        matricule = int(row["USR_MATRICULE"])
        oracle_info = oracle_by_matricule.get(matricule, {})
        item = row.to_dict()
        # Plain numeric matricule for the table (the Name column shows the
        # full_name separately); no <id>-<Name> composite here.
        item["USR_MATRICULE"] = str(matricule)
        # `or "—"` (not .get(key, "—")) because Oracle NULLs come through as
        # None, not a missing key — the old default-arg form never caught them.
        item["full_name"] = oracle_info.get("USR_NOMPRENOM") or "—"
        item["department"] = format_department(oracle_info.get("DEPARTEMENT"))
        # NOTE: confirm FLG_SUSPENDU is actually numeric (1/0) in Oracle before
        # trusting this — if it's 'Y'/'N' this will always read as False.
        item["is_suspended"] = oracle_info.get("FLG_SUSPENDU") == 1
        # Anomaly information for the Employees IDs page filter.
        item["has_zscore_anomaly"] = matricule in zscore_matricules
        item["has_forest_anomaly"] = matricule in forest_matricules
        item["has_anomaly"] = item["has_zscore_anomaly"] or item["has_forest_anomaly"]
        item["anomaly_count"] = int(item["has_zscore_anomaly"]) + int(item["has_forest_anomaly"])
        result.append(item)

    return result

@app.put("/api/collaborateur/{matricule}/edit")
def edit_collaborateur(matricule: int, update: CollaboratorUpdate, manager = Depends(get_current_manager)):
    """Edit collaborator information"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        updates = []
        params = {"matricule": matricule}

        if update.name is not None:
            updates.append("NAME = :name")
            params["name"] = update.name
        if update.email is not None:
            updates.append("EMAIL = :email")
            params["email"] = update.email
        if update.department is not None:
            updates.append("DEPARTMENT = :department")
            params["department"] = update.department

        if updates:
            query = f"UPDATE COLLABORATORS SET {', '.join(updates)} WHERE USR_MATRICULE = :matricule"
            cursor.execute(query, params)
            conn.commit()

        return {"status": "success", "matricule": matricule}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        conn.close()

@app.delete("/api/collaborateur/{matricule}/deactivate")
def deactivate_collaborateur(matricule: int, manager = Depends(get_current_manager)):
    """Deactivate a collaborator"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        query = "UPDATE COLLABORATORS SET ACTIVE = 0 WHERE USR_MATRICULE = :matricule"
        cursor.execute(query, {"matricule": matricule})
        conn.commit()
        return {"status": "success", "matricule": matricule}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        conn.close()

# ============================================================
# PREDICTIONS & ANALYTICS
# ============================================================

@app.get("/api/collaborateur/{matricule}/predictions")
def get_predictions(matricule: int, manager = Depends(get_current_manager)):
    """Get predictions for a collaborator"""
    df_predictions = load_predictions()
    row = df_predictions[df_predictions["USR_MATRICULE"] == matricule]

    if row.empty:
        raise HTTPException(status_code=404, detail="Predictions not found")

    return row.iloc[0].fillna("").to_dict()

# ============================================================
# ANOMALIES
# ============================================================

@app.get("/api/anomalies")
def get_anomalies(manager = Depends(get_current_manager)):
    """Get all anomalies"""
    result = {}

    zscore = load_anomalies()
    if not zscore.empty:
        zscore = zscore.fillna("")
        zscore["USR_MATRICULE"] = zscore["USR_MATRICULE"].apply(lambda x: format_employee_id(int(x)) if pd.notna(x) and x != "" else x)
    result["zscore"] = zscore.to_dict(orient="records") if not zscore.empty else []

    iso = load_isolation_forest()
    if not iso.empty:
        iso = iso.fillna("")
        iso["USR_MATRICULE"] = iso["USR_MATRICULE"].apply(lambda x: format_employee_id(int(x)) if pd.notna(x) and x != "" else x)
    result["isolation_forest"] = iso.to_dict(orient="records") if not iso.empty else []

    return result

@app.get("/api/collaborateur/{matricule}/anomalies")
def get_collaborateur_anomalies(matricule: int, manager = Depends(get_current_manager)):
    """Get anomalies for a specific collaborator"""
    zscore = load_anomalies()
    iso = load_isolation_forest()

    zscore_filtered = zscore[zscore["USR_MATRICULE"] == matricule].fillna("").to_dict(orient="records")
    iso_filtered = iso[iso["USR_MATRICULE"] == matricule].fillna("").to_dict(orient="records")

    return {
        "zscore": zscore_filtered,
        "isolation_forest": iso_filtered
    }

# ============================================================
# CLUSTERS
# ============================================================

@app.get("/api/clusters")
def get_clusters(manager = Depends(get_current_manager)):
    """Get cluster summary"""
    df = load_master_data()
    summary = df.groupby("profile_label").agg(
        n=("USR_MATRICULE", "count"),
        gpi_moyen=("gpi_mean", "mean"),
        volatilite=("coef_variation", "mean"),
        tendance=("gpi_slope_6m", "mean"),
    ).round(2).reset_index()
    return summary.to_dict(orient="records")

@app.get("/api/clusters/details")
def get_clusters_details(manager = Depends(get_current_manager)):
    """Get detailed cluster data"""
    df = load_master_data()
    df = df.fillna("")
    df["USR_MATRICULE"] = df["USR_MATRICULE"].apply(lambda x: format_employee_id(int(x)) if pd.notna(x) and x != "" else x)
    return df.to_dict(orient="records")

# ============================================================
# OVERVIEW / VUE D'ENSEMBLE
# ============================================================

@app.get("/api/overview")
def get_overview(manager = Depends(get_current_manager)):
    """Get overview/dashboard KPIs"""
    df = load_master_data()

    n_at_risk = len(df[df["at_risk"] == 1])
    n_stable_perf = len(df[df["profile_label"] == "Performants Stables"])
    avg_gpi = df["gpi_mean"].mean()

    return {
        "total_collaborateurs": len(df),
        "n_at_risk": n_at_risk,
        "n_stable_perf": n_stable_perf,
        "avg_gpi": round(avg_gpi, 2),
        "roc_auc": 0.96
    }

# ============================================================
# RISK ANALYSIS
# ============================================================

@app.get("/api/risk")
def get_risk_analysis(manager = Depends(get_current_manager)):
    """Risk population split, top SHAP drivers, workload, escalation queue, matrix points"""
    trend = load_trend_table()
    trend["risk_bucket"] = trend["action_recommandee"].map(RISK_BUCKET_MAP).fillna("medium")

    total = len(trend)
    counts = trend["risk_bucket"].value_counts()
    pct = (counts / total * 100).round(1)

    # Top drivers from Axe 4 SHAP explanations (axe1 model)
    shap = load_shap_axe1()
    top_drivers = []
    if not shap.empty:
        stats = (
            shap.groupby("top_factor")["top_factor_impact"]
            .agg(avg_impact="mean", frequency="count")
            .reset_index()
            .sort_values("frequency", ascending=False)
        )
        for _, row in stats.iterrows():
            top_drivers.append({
                "factor": row["top_factor"],
                "avg_impact": round(float(row["avg_impact"]), 3),
                "frequency": int(row["frequency"]),
            })

    anomalies_count = len(load_isolation_forest())

    # Workload driver from real charge data
    charge_df = load_charge_data()
    workload = None
    if not charge_df.empty:
        avg_charge = charge_df["charge_6m_moyenne"].mean()
        std_charge = charge_df["charge_6m_moyenne"].std()
        threshold = avg_charge + std_charge
        pct_high = (charge_df["charge_6m_moyenne"] > threshold).mean() * 100
        workload = {
            "avg_charge": round(float(avg_charge), 1),
            "threshold": round(float(threshold), 1),
            "pct_high_workload": round(float(pct_high), 1),
        }

    # Escalation queue: worst-performing high-risk employees
    high_risk = trend[trend["risk_bucket"] == "high"].sort_values("gpi_mean")
    escalation_queue = [
        {
            "USR_MATRICULE": format_employee_id(int(row["USR_MATRICULE"])),
            "gpi_mean": round(float(row["gpi_mean"]), 1),
            "trend_status": row["trend_status"],
            "action_recommandee": row["action_recommandee"],
        }
        for _, row in high_risk.head(5).iterrows()
    ]

    # Scatter matrix points: volatility (x) vs trend slope (y)
    matrix_points = [
        {
            "USR_MATRICULE": format_employee_id(int(row["USR_MATRICULE"])),
            "volatility": round(float(row["coef_variation"]), 3),
            "trend_slope": round(float(row["gpi_slope_6m"]), 2),
            "risk_bucket": row["risk_bucket"],
        }
        for _, row in trend.iterrows()
    ]

    return {
        "population": {
            "low": float(pct.get("low", 0)),
            "medium": float(pct.get("medium", 0)),
            "high": float(pct.get("high", 0)),
        },
        "total_collaborateurs": total,
        "anomalies_count": anomalies_count,
        "top_drivers": top_drivers[:5],
        "workload": workload,
        "escalation_queue": escalation_queue,
        "matrix_points": matrix_points,
    }

# ============================================================
# ANALYTICS
# ============================================================

@app.get("/api/analytics")
def get_analytics(manager = Depends(get_current_manager)):
    """Model quality + cohort metrics for the Analytics page"""
    axe1 = load_axe1_metrics()
    axe2 = load_axe2_summary()
    trend = load_trend_table()

    anomalies_total = len(load_anomalies()) + len(load_isolation_forest())

    return {
        "prediction_quality": round(axe2["results_augmented"]["roc_auc"] * 100, 1),
        "model_mae": round(axe1["model_mae"], 2),
        "model_rmse": round(axe1["model_rmse"], 2),
        "baseline_mae": round(axe1["baseline_mae"], 2),
        "cohorts_tracked": int(trend["action_recommandee"].nunique()),
        "collaborateurs_evaluated": axe1["train_unique_users"] + axe1["test_unique_users"],
        "anomalies": anomalies_total,
        "cv_accuracy": round(axe2["results_augmented"]["cv_accuracy_mean"] * 100, 1),
    }

# ============================================================
# SETTINGS
# ============================================================

@app.get("/api/settings")
def get_settings(manager = Depends(get_current_manager)):
    """Get manager's persisted toggle preferences (email/Slack/weekly report)."""
    return _load_or_default(
        SETTINGS_FILE,
        {
            "email_notifications": True,
            "slack_notifications": True,
            "weekly_report": False,
        },
    )

@app.put("/api/settings")
def update_settings(payload: SettingsPayload, manager = Depends(get_current_manager)):
    """Persist manager's toggle preferences."""
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(payload.dict(), f)
    return payload.dict()

# ============================================================
# PROFILE — read-only, sourced from the same UTILISATEUR record
# used by Employee IDs (get_collaborateurs_enriched). The manager
# can only change their photo and password here, not their name,
# email, department, etc. — those live in the employee record.
# ============================================================

@app.get("/api/profile")
def get_profile(manager = Depends(get_current_manager)):
    """Get the logged-in manager's own employee record + local photo, if any."""
    matricule = manager["matricule"]

    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT USR_NOMPRENOM, DEPARTEMENT, MAIL_1, TEL_1
            FROM UTILISATEUR
            WHERE USR_MATRICULE = :matricule
            """,
            {"matricule": str(matricule)},
        )
        row = cursor.fetchone()
    finally:
        conn.close()

    if row is None:
        raise HTTPException(status_code=404, detail="Fiche employé introuvable")

    full_name, department, email, phone = row

    return {
        "matricule": format_employee_id(matricule),
        "full_name": full_name or "—",
        "department": format_department(department),
        # MAIL_1/TEL_1 assumed present on UTILISATEUR — same columns already
        # used by the live collaborateur endpoint for CollaboratorDetail.jsx.
        # Confirm these column names against your schema if this errors.
        "email": email or "—",
        "phone": phone or "—",
        "photo_url": _photo_url_for(matricule),
    }

@app.put("/api/profile/photo")
def upload_profile_photo(file: UploadFile = File(...), manager = Depends(get_current_manager)):
    """Upload/replace the logged-in manager's profile photo, keyed by matricule
    so it persists across sessions and doesn't collide between managers."""
    matricule = manager["matricule"]
    ALLOWED = {".png", ".jpg", ".jpeg", ".gif", ".webp"}

    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED:
        raise HTTPException(status_code=400, detail="Format d'image non supporté.")

    # remove any previous photo under a different extension for this matricule
    for old_ext in ALLOWED:
        old_path = os.path.join(UPLOADS_DIR, f"{matricule}{old_ext}")
        if os.path.exists(old_path):
            os.remove(old_path)

    dest = os.path.join(UPLOADS_DIR, f"{matricule}{ext}")
    with open(dest, "wb") as f:
        shutil.copyfileobj(file.file, f)

    return {"photo_url": _photo_url_for(matricule)}

@app.put("/api/profile/password")
def update_password(payload: PasswordChangePayload, manager = Depends(get_current_manager)):
    """Change the logged-in manager's password (defaults to '1' until changed)."""
    matricule = manager["matricule"]

    if _hash_password(payload.current_password) != _get_password_hash(matricule):
        raise HTTPException(status_code=401, detail="Mot de passe actuel incorrect")
    if not payload.new_password:
        raise HTTPException(status_code=400, detail="Le nouveau mot de passe ne peut pas être vide")

    _set_password_hash(matricule, _hash_password(payload.new_password))
    return {"status": "success"}

# ============================================================
# NOTIFICATIONS — generated from real Axe 2/3/4 data, not stored.
# Every call recomputes from current CSVs/JSON, so there's no
# read/unread persistence or real timestamps yet — see note at
# the bottom of this section.
# ============================================================

@app.get("/api/notifications")
def get_notifications(manager = Depends(get_current_manager)):
    """Real-data-derived notification feed: high risk, anomalies, coaching, workload."""
    trend = load_trend_table()
    trend["risk_bucket"] = trend["action_recommandee"].map(RISK_BUCKET_MAP).fillna("medium")
    predictions = load_predictions()

    trend = trend.merge(
        predictions[["USR_MATRICULE", "risk_probability"]],
        on="USR_MATRICULE", how="left"
    )

    notifications = []
    notif_id = 0

    # --- Risk: highest risk_probability collaborators currently in the
    # high-risk bucket. Real thresholding, not fabricated copy.
    high_risk = trend[trend["risk_bucket"] == "high"].dropna(subset=["risk_probability"])
    high_risk = high_risk.sort_values("risk_probability", ascending=False)

    for _, row in high_risk.head(3).iterrows():
        pct = round(float(row["risk_probability"]) * 100)
        notif_id += 1
        notifications.append({
            "id": notif_id,
            "category": "risk",
            "USR_MATRICULE": int(row['USR_MATRICULE']),
            "tag": "Urgent" if pct >= 70 else "Warning",
            "title": f"{format_employee_id(int(row['USR_MATRICULE']))} risk probability at {pct}%",
            "desc": f"Trend status: {row['trend_status']}. Recommended action: {row['action_recommandee']}.",
            "meta": f"Risque — modèle de classification ({pct}%)",
            "action_label": "Review",
        })

    # --- Risk: Isolation Forest anomalies, strongest first
    iso = load_isolation_forest()
    if not iso.empty:
        iso_sorted = iso.sort_values("isolation_score").head(2)
        for _, row in iso_sorted.iterrows():
            notif_id += 1
            notifications.append({
                "id": notif_id,
                "category": "risk",
                "USR_MATRICULE": int(row['USR_MATRICULE']),
                "tag": "Warning",
                "title": f"Anomaly detected for {format_employee_id(int(row['USR_MATRICULE']))}",
                "desc": f"QUAL={row['QUAL']:.1f}, DEPASS={row['DEPASS']:.1f} — flagged by Isolation Forest.",
                "meta": f"Anomalie — Isolation Forest, {row.get('MOIS', '')}/{row.get('ANNEE', '')}",
                "action_label": "Review",
            })

    # --- Suggestion: high workload but low risk (matches the distinction
    # already used in the Axe 4 recommendation engine)
    charge_df = load_charge_data()
    if not charge_df.empty:
        merged = charge_df.merge(
            predictions[["USR_MATRICULE", "risk_probability"]],
            on="USR_MATRICULE", how="left"
        )
        avg_charge = merged["charge_6m_moyenne"].mean()
        std_charge = merged["charge_6m_moyenne"].std()
        threshold = avg_charge + std_charge
        overloaded_low_risk = merged[
            (merged["charge_6m_moyenne"] > threshold) &
            (merged["risk_probability"] < 0.3)
        ].sort_values("charge_6m_moyenne", ascending=False)

        if not overloaded_low_risk.empty:
            row = overloaded_low_risk.iloc[0]
            notif_id += 1
            notifications.append({
                "id": notif_id,
                "category": "coaching",
                "USR_MATRICULE": int(row['USR_MATRICULE']),
                "tag": "Suggestion",
                "title": f"Reduce workload for {format_employee_id(int(row['USR_MATRICULE']))}",
                "desc": f"Charge at {row['charge_6m_moyenne']:.0f}% with low performance risk — operational overload signal.",
                "meta": f"Déclenché par : charge {row['charge_6m_moyenne']:.0f}% > seuil {threshold:.0f}%",
                "action_label": "Review",
            })

    urgent_count = sum(1 for n in notifications if n["tag"] == "Urgent")
    summary = {
        "risk_alerts": sum(1 for n in notifications if n["category"] == "risk"),
        "coaching_plans": sum(1 for n in notifications if n["category"] == "coaching"),
    }

    return {
        "unread_count": len(notifications),  # no read/unread state yet, see note below
        "urgent_count": urgent_count,
        "summary": summary,
        "notifications": notifications,
    }

# NOTE: this recomputes from source data every request, so there's no
# persisted "read" state and no real timestamps (the old UI's "4 min. ago" /
# "Yesterday · 16:42" was invented — removed rather than faked). If you want
# real timestamps and read/unread tracking, that needs an actual
# notifications table with created_at/read_at columns — flag it if you want
# that built instead of the stateless version here.

# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/")
def root():
    return {
        "status": "API en ligne",
        "mode": "base de données en direct" if USE_LIVE_DB else "fichiers locaux (CSV)",
        "version": "2.0"
    }