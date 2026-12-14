"""Enforcement point: evaluate policy before any data query is executed."""
import json, uuid
from pathlib import Path
from .policy_engine import PolicyEngine
from . import storage

ROOT = Path(__file__).resolve().parents[1]
POLICY_ENGINE = PolicyEngine(ROOT / "config" / "policies.json")


def load_users():
    with open(ROOT / "config" / "users.json", encoding="utf-8") as file:
        return json.load(file)


def build_environment(ip_address="10.20.1.15", secure_connection=True, hour=11):
    return {
      "ip_address": ip_address,
      "ip_trusted": ip_address.startswith(("10.", "192.168.", "172.16.")),
      "secure_connection": bool(secure_connection),
      "hour": int(hour),
      "business_hours": 9 <= int(hour) < 18
    }


def request_access(user: dict, table: str, action: str, target_tenant: str,
                   ip_address="10.20.1.15", secure_connection=True, hour=11):
    storage.init_db()
    environment = build_environment(ip_address, secure_connection, hour)
    resource = storage.get_resource(table, target_tenant)
    request_id = str(uuid.uuid4())
    decision = POLICY_ENGINE.evaluate(user, resource, action, environment)
    storage.write_audit(user, resource, action, decision, environment, request_id)
    rows = []
    if decision.allowed and action in {"read", "export"}:
        rows = storage.query_tenant_table(table, target_tenant)
    return {"request_id": request_id, "decision": decision, "rows": rows,
            "resource": resource, "environment": environment}
