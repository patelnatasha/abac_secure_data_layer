import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import streamlit as st
import pandas as pd
from src.access_service import load_users, request_access
from src import storage

st.set_page_config(page_title="Sentinel | Secure Analytics", page_icon="🔐", layout="wide")
st.title("🔐 Sentinel — Secure Analytics Access")
st.caption("Attribute-Based Access Control (ABAC) | Multi-tenant data access demonstration")
storage.init_db()
users = load_users()
user_by_label = {f"{u['name']} · {u['department']} · {u['tenant_id']}": u for u in users}

with st.sidebar:
    st.header("Access request")
    selected = st.selectbox("Select user persona", list(user_by_label))
    user = user_by_label[selected]
    table = st.selectbox("Data resource", ["sales_orders", "patient_visits", "finance_transactions"])
    action = st.selectbox("Requested action", ["read", "export", "update"])
    tenant = st.selectbox("Requested tenant partition", ["northstar_retail", "medaxis_health", "bluepeak_finance"])
    ip = st.text_input("Client IP address", "10.20.1.15")
    secure = st.toggle("Secure connection (TLS)", value=True)
    hour = st.slider("Request hour (24-hour clock)", 0, 23, 11)
    submit = st.button("Evaluate access", type="primary", use_container_width=True)

c1,c2,c3,c4 = st.columns(4)
c1.metric("Registered personas", len(users))
c2.metric("Protected resources", 3)
c3.metric("Policy rules", 3)
c4.metric("Default policy", "DENY")

st.subheader("User attributes")
profile = {k:user[k] for k in ["user_id","name","title","department","tenant_id","clearance","status"]}
st.dataframe(pd.DataFrame([profile]), use_container_width=True, hide_index=True)

if submit:
    try:
        result = request_access(user, table, action, tenant, ip, secure, hour)
        decision = result["decision"]
        st.divider()
        if decision.allowed:
            st.success(f"ACCESS GRANTED — policy {decision.policy_id}")
            st.caption(decision.reason)
            if result["rows"]:
                st.subheader("Tenant-scoped result")
                frame = pd.DataFrame(result["rows"])
                # Export is a demo action: data is displayed, not written to disk.
                st.dataframe(frame, use_container_width=True, hide_index=True)
                st.download_button("Download authorized CSV", frame.to_csv(index=False),
                                   file_name=f"{table}_{tenant}.csv", mime="text/csv",
                                   disabled=(action != "export"))
            else:
                st.info("Access was allowed, but this tenant has no matching rows in this resource.")
        else:
            st.error(f"ACCESS DENIED — {decision.policy_id}")
            st.write(decision.reason)
        st.caption(f"Request ID: {result['request_id']} · Evaluated: {decision.evaluated_at}")
    except Exception as exc:
        st.error(f"Request could not be processed: {exc}")

st.divider()
st.subheader("Recent access audit")
audit = storage.get_audit(100)
if audit:
    audit_df = pd.DataFrame(audit)
    st.dataframe(audit_df[["timestamp","user_name","tenant_id","resource","action","decision","policy_id","ip_address","request_id"]],
                 use_container_width=True, hide_index=True)
else:
    st.info("No access attempts recorded yet. Submit a request to create the first audit event.")
st.caption("Demo note: use synthetic records only. Production deployments need identity integration, secrets management, encrypted storage, network controls and a reviewed policy lifecycle.")
