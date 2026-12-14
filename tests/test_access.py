import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.access_service import load_users, request_access

USERS = {u["user_id"]: u for u in load_users()}


def test_sales_user_reads_own_tenant():
    result = request_access(USERS["U1001"], "sales_orders", "read", "northstar_retail")
    assert result["decision"].allowed
    assert all(row["tenant_id"] == "northstar_retail" for row in result["rows"])


def test_cross_tenant_access_denied():
    result = request_access(USERS["U1001"], "sales_orders", "read", "bluepeak_finance")
    assert not result["decision"].allowed
    assert result["rows"] == []


def test_finance_user_can_read_restricted_own_tenant():
    result = request_access(USERS["U1002"], "finance_transactions", "read", "northstar_retail")
    assert result["decision"].allowed


def test_untrusted_ip_denied_for_restricted_data():
    result = request_access(USERS["U1002"], "finance_transactions", "read", "northstar_retail", "8.8.8.8")
    assert not result["decision"].allowed


def test_suspended_user_denied():
    result = request_access(USERS["U4001"], "sales_orders", "read", "northstar_retail")
    assert not result["decision"].allowed


def test_export_only_during_business_hours():
    user = USERS["U2001"]
    allowed = request_access(user, "sales_orders", "export", "medaxis_health", hour=11)
    denied = request_access(user, "sales_orders", "export", "medaxis_health", hour=21)
    assert allowed["decision"].allowed
    assert not denied["decision"].allowed
