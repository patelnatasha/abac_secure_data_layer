import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from src.access_service import load_users, request_access
from src import storage


def main():
    storage.init_db()
    users = load_users()
    print("\nSENTINEL - SECURE DATA ACCESS LAYER")
    for i, user in enumerate(users, 1):
        print(f"{i}. {user['name']} | {user['department']} | {user['tenant_id']} | {user['status']}")
    try:
        user = users[int(input("\nChoose user number: ")) - 1]
        tables = ["sales_orders", "patient_visits", "finance_transactions"]
        for i, name in enumerate(tables, 1): print(f"{i}. {name}")
        table = tables[int(input("Choose table: ")) - 1]
        action = input("Action (read/export/update): ").strip().lower()
        tenant = input("Target tenant (northstar_retail/medaxis_health/bluepeak_finance): ").strip()
        ip = input("Client IP [10.20.1.15]: ").strip() or "10.20.1.15"
        secure = input("Secure connection? (y/n) [y]: ").strip().lower() != "n"
        hour = int(input("Request hour 0-23 [11]: ") or "11")
        result = request_access(user, table, action, tenant, ip, secure, hour)
        decision = result["decision"]
        print(f"\n{decision.effect.upper()} | {decision.policy_id}\n{decision.reason}")
        print(f"Request ID: {result['request_id']}")
        for row in result["rows"]: print(row)
    except (ValueError, IndexError):
        print("Invalid input. Please run the command again.")

if __name__ == "__main__": main()
