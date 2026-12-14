"""SQLite storage, realistic demo data, tenant-scoped data access and audit trail."""
import sqlite3, json, csv
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "analytics.db"
ALLOWED_TABLES = {"sales_orders", "patient_visits", "finance_transactions"}


def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS sales_orders (
          order_id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL, order_date TEXT,
          region TEXT, product TEXT, quantity INTEGER, unit_price REAL,
          order_total REAL, customer_segment TEXT, sensitivity TEXT NOT NULL DEFAULT 'internal'
        );
        CREATE TABLE IF NOT EXISTS patient_visits (
          visit_id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL, visit_date TEXT,
          department TEXT, visit_type TEXT, wait_minutes INTEGER,
          satisfaction_score INTEGER, patient_name TEXT, diagnosis_code TEXT,
          sensitivity TEXT NOT NULL DEFAULT 'restricted'
        );
        CREATE TABLE IF NOT EXISTS finance_transactions (
          transaction_id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL, transaction_date TEXT,
          cost_center TEXT, category TEXT, amount REAL, payment_method TEXT,
          account_reference TEXT, sensitivity TEXT NOT NULL DEFAULT 'restricted'
        );
        CREATE TABLE IF NOT EXISTS access_audit (
          audit_id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TEXT NOT NULL,
          user_id TEXT, user_name TEXT, tenant_id TEXT, resource TEXT, action TEXT,
          decision TEXT, policy_id TEXT, reason TEXT, ip_address TEXT,
          secure_connection INTEGER, environment_json TEXT, request_id TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_sales_tenant ON sales_orders(tenant_id);
        CREATE INDEX IF NOT EXISTS idx_patient_tenant ON patient_visits(tenant_id);
        CREATE INDEX IF NOT EXISTS idx_finance_tenant ON finance_transactions(tenant_id);
        CREATE INDEX IF NOT EXISTS idx_audit_time ON access_audit(timestamp);
        """)
        # Seed only once, preserving user data on subsequent starts.
        if con.execute("SELECT COUNT(*) FROM sales_orders").fetchone()[0] == 0:
            rows = [
              ("SO-4101","northstar_retail","2026-11-03","West","Wireless Headphones",18,2499,44982,"Returning","internal"),
              ("SO-4102","northstar_retail","2026-11-05","South","Smart Watch",12,3999,47988,"New","internal"),
              ("SO-4103","northstar_retail","2026-11-09","West","Laptop Stand",35,1299,45465,"Business","internal"),
              ("SO-4104","northstar_retail","2026-11-12","North","USB-C Hub",22,1899,41778,"Returning","internal"),
              ("SO-5101","medaxis_health","2026-11-04","Central","Diagnostic Package",8,3200,25600,"Corporate","confidential"),
              ("SO-6101","bluepeak_finance","2026-11-07","West","Advisory Service",5,12500,62500,"Enterprise","confidential")]
            con.executemany("INSERT INTO sales_orders VALUES (?,?,?,?,?,?,?,?,?,?)", rows)
        if con.execute("SELECT COUNT(*) FROM patient_visits").fetchone()[0] == 0:
            rows = [
              ("PV-8001","medaxis_health","2026-11-10","Cardiology","Follow-up",18,5,"Demo Patient A","I10","restricted"),
              ("PV-8002","medaxis_health","2026-11-11","Orthopedics","Consultation",31,4,"Demo Patient B","M25.5","restricted"),
              ("PV-8003","medaxis_health","2026-11-12","Pediatrics","Follow-up",14,5,"Demo Patient C","J06.9","restricted"),
              ("PV-9001","northstar_retail","2026-11-12","Occupational Health","Screening",9,4,"Demo Patient D","Z00.0","restricted")]
            con.executemany("INSERT INTO patient_visits VALUES (?,?,?,?,?,?,?,?,?,?)", rows)
        if con.execute("SELECT COUNT(*) FROM finance_transactions").fetchone()[0] == 0:
            rows = [
              ("FT-7001","northstar_retail","2026-11-01","CC-RETAIL-01","Inventory",185000,"Bank Transfer","ACCT-NS-001","restricted"),
              ("FT-7002","northstar_retail","2026-11-06","CC-RETAIL-02","Logistics",42750,"UPI","ACCT-NS-002","restricted"),
              ("FT-7101","medaxis_health","2026-11-08","CC-MED-01","Equipment",312000,"Bank Transfer","ACCT-MX-001","restricted"),
              ("FT-7201","bluepeak_finance","2026-11-09","CC-FIN-01","Cloud Services",68500,"Corporate Card","ACCT-BP-001","restricted")]
            con.executemany("INSERT INTO finance_transactions VALUES (?,?,?,?,?,?,?,?,?)", rows)


def get_resource(table: str, target_tenant: str):
    if table not in ALLOWED_TABLES:
        raise ValueError("Unknown resource. Table is not on the allow-list.")
    # Metadata is defined by the resource catalogue; target_tenant is the
    # requested data partition and is independently checked by the PDP.
    sensitivity = "restricted" if table in {"patient_visits", "finance_transactions"} else "internal"
    return {"name": table, "tenant_id": target_tenant, "sensitivity": sensitivity}


def query_tenant_table(table: str, tenant_id: str, limit: int = 200):
    if table not in ALLOWED_TABLES:
        raise ValueError("Table not allowed")
    limit = max(1, min(int(limit), 500))
    with connect() as con:
        # Table identifier comes only from the fixed allow-list; values are bound.
        rows = con.execute(f"SELECT * FROM {table} WHERE tenant_id = ? LIMIT ?", (tenant_id, limit)).fetchall()
    return [dict(row) for row in rows]


def write_audit(subject, resource, action, decision, environment, request_id):
    with connect() as con:
        con.execute("""INSERT INTO access_audit
        (timestamp,user_id,user_name,tenant_id,resource,action,decision,policy_id,reason,ip_address,secure_connection,environment_json,request_id)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""", (
          decision.evaluated_at, subject.get("user_id"), subject.get("name"), subject.get("tenant_id"),
          resource.get("name"), action, decision.effect, decision.policy_id, decision.reason,
          environment.get("ip_address"), int(bool(environment.get("secure_connection"))),
          json.dumps(environment, sort_keys=True), request_id))


def get_audit(limit=100):
    with connect() as con:
        rows = con.execute("SELECT * FROM access_audit ORDER BY audit_id DESC LIMIT ?", (min(int(limit),500),)).fetchall()
    return [dict(row) for row in rows]
