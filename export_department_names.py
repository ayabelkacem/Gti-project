"""
Run this ONCE while on-site with Oracle access, from the project root:

    python export_department_names.py

It writes department_names.csv (department code -> readable label) next to
your other CSVs, so department names show up correctly even off-site,
same pattern as employee_names.csv from export_employee_names.py.

Re-run it any time the department list changes while you're on-site again.
"""
import os
import csv
import oracledb

os.environ.setdefault("NLS_LANG", "AMERICAN_AMERICA.AL32UTF8")
oracledb.init_oracle_client(lib_dir=r"C:\oracle\instantclient_21_x\instantclient_23_26")

from backend.db_config import DB_HOST, DB_PORT, DB_SERVICE, DB_USER, DB_PASSWORD

dsn = oracledb.makedsn(DB_HOST, DB_PORT, service_name=DB_SERVICE)
conn = oracledb.connect(user=DB_USER, password=DB_PASSWORD, dsn=dsn)
cursor = conn.cursor()
cursor.execute("SELECT IDNOM, LIB1 FROM RHNOM WHERE CNOM = '050'")

output_path = os.path.join(os.path.dirname(__file__), "department_names.csv")
written = 0

with open(output_path, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["IDNOM", "LIB1"])
    for idnom, lib1 in cursor:
        writer.writerow([idnom, lib1])
        written += 1

conn.close()
print(f"Done -> {output_path}")
print(f"  {written} department codes written")