# Sentinel — Secure Data Access Layer with ABAC

A Python demonstration of attribute-based access control for a multi-tenant analytics platform. The application evaluates subject, resource, action and environment attributes before it queries tenant data. It includes a Streamlit dashboard, interactive CLI, SQLite datasets, JSON policies, audit logging and automated tests.

## Features

- Configuration-driven ABAC policies (`config/policies.json`); no role-only authorization checks.
- PDP with allow/deny decisions, policy IDs, explanations and default-deny behavior.
- Multi-tenant row isolation: successful reads are always filtered by the requested tenant.
- Subject attributes: department, tenant, clearance and account status.
- Resource attributes: table name, tenant partition and sensitivity.
- Action attributes: `read`, `export`, `update`.
- Environment attributes: client IP, trusted-network flag, secure connection and business hours.
- Audit trail in SQLite for both allowed and denied requests.
- Synthetic sales, patient-visit and finance records.
- Streamlit dashboard and terminal CLI.
- Pytest coverage for tenant isolation, restricted data, suspended accounts and export windows.

## Requirements

- Python 3.11 or newer
- pip
- Windows, macOS or Linux

## Setup (Windows PowerShell)

```powershell
cd abac_secure_data_layer
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks activation, run this once in the current terminal:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## Run the dashboard

```powershell
streamlit run app.py
```

Streamlit prints a local URL (normally `http://localhost:8501`). Open it in your browser. Choose a persona, resource, action and target tenant, then click **Evaluate access**. Change the IP, secure-connection toggle or request hour to test environmental policies. Every evaluation is recorded in the Recent access audit table.

## Run the CLI

```powershell
python cli.py
```

Select a user and resource, enter an action and target tenant, and inspect the decision and returned rows.

## Run automated tests

```powershell
python -m pytest -v
```

## Example scenarios

| Scenario | Expected result | Why |
|---|---|---|
| Aarav reads Northstar sales orders over TLS | Allow | Active user, matching tenant and internal data |
| Aarav reads BluePeak sales orders | Deny | Requested tenant does not match user's tenant |
| Meera reads Northstar finance transactions from trusted IP over TLS | Allow | Finance department, clearance 3, matching tenant and trusted environment |
| Meera reads restricted finance data from public IP | Deny | Restricted-data policy requires trusted IP |
| Kabir reads Northstar sales orders | Deny | Account is suspended |
| Rohan exports MedAxis sales orders at 11:00 | Allow | Manager, clearance 2, matching tenant, TLS and business hours |
| Rohan exports MedAxis sales orders at 21:00 | Deny | Outside business hours |
| Any user attempts `update` | Deny | No update policy is configured; default deny applies |

## How the request flows

1. The user submits a request in the dashboard or CLI.
2. The access service constructs the subject, resource, action and environment context.
3. The PDP loads and evaluates matching JSON policies.
4. An explicit deny takes precedence; otherwise a matching allow policy grants access. No match means deny.
5. The decision is written to the audit table, including denied attempts.
6. Only an allowed `read` or `export` request reaches the query function.
7. The query function uses a fixed table allow-list and parameterized tenant filter.

## Policy model

A policy has an ID, description, effect, permitted actions and a list of conditions. Supported operators are `eq`, `ne`, `in`, `gte`, `lte`, `contains` and `eq_fact`. `eq_fact` compares two attributes in the request context, such as the user's tenant and requested resource tenant. Policies can be extended in `config/policies.json` without changing the PDP code.

## Audit data

The `access_audit` table records timestamp, user identity, tenant, resource, action, decision, policy ID, explanation, client IP, secure-connection state, environment context and request ID. Use the dashboard's Recent access audit section to inspect decisions. The database file is created automatically at `data/analytics.db` the first time the app runs.

## GitHub setup

```powershell
git init
git add .
git commit -m "Build ABAC secure data access layer"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/abac-secure-data-layer.git
git push -u origin main
```

Create an empty GitHub repository first and replace `YOUR_USERNAME` with your GitHub username. The generated SQLite database is excluded by `.gitignore`; it is recreated with demo records on first run.

## Important production hardening

This is an educational reference implementation, not a production security gateway. For production, integrate a trusted identity provider (OIDC/OAuth2), derive user identity from verified tokens rather than a dashboard selector, use TLS termination and trusted proxy configuration, protect and encrypt the database, move audit events to append-only centralized storage, add policy versioning and approvals, validate resource metadata from a trusted catalogue, implement real update semantics with transaction controls, add rate limits and monitoring, and run security reviews. Do not use the synthetic demo personas as real authentication.
