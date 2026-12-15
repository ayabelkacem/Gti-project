# export_employee_names.py — run once on-site, caches names for offline use
import oracledb, csv, os
os.environ.setdefault("NLS_LANG", "AMERICAN_AMERICA.AL32UTF8")
oracledb.init_oracle_client(lib_dir=r"C:\oracle\instantclient_21_x\instantclient_23_26")
from backend.db_config import DB_HOST, DB_PORT, DB_SERVICE, DB_USER, DB_PASSWORD

dsn = oracledb.makedsn(DB_HOST, DB_PORT, service_name=DB_SERVICE)
conn = oracledb.connect(user=DB_USER, password=DB_PASSWORD, dsn=dsn)
cur = conn.cursor()
cur.execute("SELECT USR_MATRICULE, USR_NOMPRENOM FROM UTILISATEUR")

with open("employee_names.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["USR_MATRICULE", "USR_NOMPRENOM"])
    for matricule, name in cur:
        try:
            writer.writerow([int(matricule), name])
        except (ValueError, TypeError):
            continue  # skip 'AUTO' and any other non-numeric matricules
conn.close()
print("Done -> employee_names.csv")