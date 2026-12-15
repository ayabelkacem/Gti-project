"""
live_db.py — real, live-DB-backed collaborator operations.

Sourced from the REAL tables (confirmed via on-site inspection):
  - UTILISATEUR : real employee records (USR_MATRICULE, USR_NOMPRENOM, MAIL_1, DEPARTEMENT, GPI_SCORE, etc.)
  - HIERARCHIE  : manager relationships (MATRICULE -> MAT_SUP)

Deliberately does NOT support creating new UTILISATEUR rows (real HR action,
constraints not fully mapped yet). Supports safe field edits and reversible
deactivation only.

Add this to main.py:

    from live_db import router as live_router
    app.include_router(live_router)
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
import oracledb
from backend.db_config import get_db_config

router = APIRouter(prefix="/api/live", tags=["live-db"])

_thick_mode_initialized = False

def get_db_connection():
    global _thick_mode_initialized
    if not _thick_mode_initialized:
        oracledb.init_oracle_client(lib_dir=r"C:\oracle\instantclient_21_x\instantclient_23_26")
        _thick_mode_initialized = True
    db_host, db_port, db_service, db_user, db_password = get_db_config()
    dsn = oracledb.makedsn(db_host, db_port, service_name=db_service)
    return oracledb.connect(user=db_user, password=db_password, dsn=dsn)

# Fields a manager dashboard is allowed to edit.
# Deliberately excludes: USR_MOTDEPASSE, RIB, SAL_REGIE, GRADE, CONTRAT, etc.
EDITABLE_FIELDS = {
    "MAIL_1": "email",
    "TEL_1": "phone_primary",
    "TEL_2": "phone_secondary",
}

class CollaboratorEdit(BaseModel):
    email: Optional[str] = None
    phone_primary: Optional[str] = None
    phone_secondary: Optional[str] = None


def format_employee_id(matricule):
    # Some rows have non-numeric matricules (e.g. an 'AUTO' placeholder);
    # return those as-is instead of crashing the whole listing.
    try:
        return str(int(matricule))
    except (TypeError, ValueError):
        return str(matricule) if matricule is not None else None


# ------------------------------------------------------------------
# DEPARTMENT CODES -> DISPLAY NAMES — the Oracle DEPARTEMENT column
# stores numeric codes (e.g. 6743); these translate them to readable
# names (e.g. "Opérations").
#
# The full list lives in department_names.csv at the project root,
# built on-site via export_department_names.py (SELECT IDNOM, LIB1 FROM
# RHNOM WHERE CNOM = '050') — same offline-cache pattern as
# employee_names.csv, so names display even without Oracle access.
# ------------------------------------------------------------------
import os

_DEPT_CSV_PATH = os.path.join(os.path.dirname(__file__), "..", "department_names.csv")

def _load_department_names():
    """code -> label dict from the cached CSV. Empty if the file is missing."""
    try:
        import csv
        mapping = {}
        with open(_DEPT_CSV_PATH, newline="", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                code = str(row["IDNOM"]).strip()
                label = str(row["LIB1"] or "").strip()
                if code:
                    mapping[code] = label or code
        return mapping
    except FileNotFoundError:
        return {}

DEPARTMENT_NAMES = _load_department_names()

def department_name(oracle_value):
    """Display name for a department code; falls back to the raw value."""
    if oracle_value is None:
        return None
    key = str(oracle_value).strip()
    return DEPARTMENT_NAMES.get(key, oracle_value)

def department_code(value):
    """
    Reverse lookup for writes: given a display name ("Marketing") or an
    already-numeric code ("6740"), return the Oracle DEPARTEMENT code.
    Unknown values pass through unchanged so nothing is silently dropped.
    """
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    for code, label in DEPARTMENT_NAMES.items():
        if text == label:
            return code
    return text


@router.get("/collaborateurs")
def list_live_collaborateurs():
    """Real employee list from UTILISATEUR, joined with their manager's name via HIERARCHIE."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                u.USR_MATRICULE,
                u.USR_NOMPRENOM,
                u.MAIL_1,
                u.DEPARTEMENT,
                u.GPI_SCORE,
                u.FLG_SUSPENDU,
                u.DATE_RECRUTEMENT,
                h.MAT_SUP,
                sup.USR_NOMPRENOM AS MANAGER_NAME
            FROM UTILISATEUR u
            LEFT JOIN HIERARCHIE h ON h.MATRICULE = u.USR_MATRICULE
            LEFT JOIN UTILISATEUR sup ON sup.USR_MATRICULE = h.MAT_SUP
            ORDER BY u.USR_NOMPRENOM
        """)
        cols = [d[0] for d in cursor.description]
        rows = []
        for row in cursor.fetchall():
            r = dict(zip(cols, row))
            r["USR_MATRICULE"] = format_employee_id(r["USR_MATRICULE"])
            if r.get("MAT_SUP"):
                r["MAT_SUP"] = format_employee_id(r["MAT_SUP"])
            r["DEPARTEMENT"] = department_name(r.get("DEPARTEMENT"))
            rows.append(r)
        return rows
    finally:
        conn.close()


@router.get("/collaborateur/{matricule}")
def get_live_collaborateur(matricule: str):
    """Single real employee, with manager info."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                u.USR_MATRICULE, u.USR_NOMPRENOM, u.MAIL_1, u.TEL_1, u.TEL_2,
                u.DEPARTEMENT, u.GPI_SCORE, u.FLG_SUSPENDU, u.DATE_RECRUTEMENT,
                u.GRADE, u.CODE_FONCTION,
                h.MAT_SUP, sup.USR_NOMPRENOM AS MANAGER_NAME
            FROM UTILISATEUR u
            LEFT JOIN HIERARCHIE h ON h.MATRICULE = u.USR_MATRICULE
            LEFT JOIN UTILISATEUR sup ON sup.USR_MATRICULE = h.MAT_SUP
            WHERE u.USR_MATRICULE = :matricule
        """, {"matricule": matricule})
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Collaborateur non trouvé")
        cols = [d[0] for d in cursor.description]
        data = dict(zip(cols, row))
        data["USR_MATRICULE"] = format_employee_id(data["USR_MATRICULE"])
        if data.get("MAT_SUP"):
            data["MAT_SUP"] = format_employee_id(data["MAT_SUP"])
        data["DEPARTEMENT"] = department_name(data.get("DEPARTEMENT"))
        return data
    finally:
        conn.close()


@router.put("/collaborateur/{matricule}")
def edit_live_collaborateur(matricule: str, update: CollaboratorEdit):
    """Edit only whitelisted, non-sensitive fields."""
    updates = []
    params = {"matricule": matricule}
    payload = update.dict(exclude_unset=True)

    for db_col, field_name in EDITABLE_FIELDS.items():
        if field_name in payload and payload[field_name] is not None:
            updates.append(f"{db_col} = :{field_name}")
            params[field_name] = payload[field_name]

    if not updates:
        raise HTTPException(status_code=400, detail="Aucun champ modifiable fourni")

    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        query = f"UPDATE UTILISATEUR SET {', '.join(updates)} WHERE USR_MATRICULE = :matricule"
        cursor.execute(query, params)
        if cursor.rowcount == 0:
            conn.rollback()
            raise HTTPException(status_code=404, detail="Collaborateur non trouvé")
        conn.commit()
        return {"status": "success", "matricule": format_employee_id(matricule), "updated_fields": list(payload.keys())}
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        conn.close()


@router.put("/collaborateur/{matricule}/deactivate")
def deactivate_live_collaborateur(matricule: str):
    """Reversible: sets FLG_SUSPENDU = 1. Does not delete anything."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE UTILISATEUR SET FLG_SUSPENDU = 1 WHERE USR_MATRICULE = :matricule",
            {"matricule": matricule}
        )
        if cursor.rowcount == 0:
            conn.rollback()
            raise HTTPException(status_code=404, detail="Collaborateur non trouvé")
        conn.commit()
        return {"status": "success", "matricule": format_employee_id(matricule), "action": "deactivated"}
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        conn.close()


@router.put("/collaborateur/{matricule}/reactivate")
def reactivate_live_collaborateur(matricule: str):
    """Reverses a deactivation: sets FLG_SUSPENDU = 0."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE UTILISATEUR SET FLG_SUSPENDU = 0 WHERE USR_MATRICULE = :matricule",
            {"matricule": matricule}
        )
        if cursor.rowcount == 0:
            conn.rollback()
            raise HTTPException(status_code=404, detail="Collaborateur non trouvé")
        conn.commit()
        return {"status": "success", "matricule": format_employee_id(matricule), "action": "reactivated"}
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        conn.close()
# ============================================================
# CREATE COLLABORATOR
# ============================================================

class CollaboratorCreate(BaseModel):
    USR_MATRICULE: int
    name: str
    email: Optional[str] = None
    department: Optional[str] = None

@router.get("/departments")
def list_departments():
    """
    Department options for forms/dropdowns: [{code, name}] from the cached
    department_names.csv export, sorted by name.
    """
    return [
        {"code": code, "name": name}
        for code, name in sorted(DEPARTMENT_NAMES.items(), key=lambda kv: kv[1])
    ]

@router.post("/collaborateur")
def create_live_collaborateur(create: CollaboratorCreate):
    """Create a new collaborateur (if USR_MATRICULE doesn't exist yet)."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        # Check if collaborateur already exists
        cursor.execute(
            "SELECT USR_MATRICULE FROM UTILISATEUR WHERE USR_MATRICULE = :matricule",
            {"matricule": create.USR_MATRICULE}
        )
        if cursor.fetchone():
            raise HTTPException(status_code=409, detail="Collaborateur deja existant")
        # Insert new collaborateur. The form sends the display NAME
        # ("Marketing") — translate it back to the Oracle DEPARTEMENT code
        # so stored values stay consistent with the rest of the table.
        cursor.execute(
            """INSERT INTO UTILISATEUR
               (USR_MATRICULE, USR_NOMPRENOM, MAIL_1, TEL_1, TEL_2,
                DEPARTEMENT, FLG_SUSPENDU, DATE_RECRUTEMENT)
               VALUES (:matricule, :name, :email, NULL, NULL,
                       :department, 0, SYSDATE)""",
            {
                "matricule": create.USR_MATRICULE,
                "name": create.name,
                "email": create.email,
                "department": department_code(create.department),
            }
        )
        conn.commit()
        return {
            "status": "success",
            "matricule": format_employee_id(create.USR_MATRICULE),
            "message": "Collaborateur cree avec succes"
        }
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        conn.close()