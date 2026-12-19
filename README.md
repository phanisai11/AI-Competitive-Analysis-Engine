# AI Competitive Analysis Engine (FastAPI + Reusable n8n Workflow)

A production-grade Proof of Concept (PoC) demonstrating:
1. **Backend–n8n Integration:** Python FastAPI triggering and tracking a reusable n8n workflow with state machines and callbacks.
2. **Customer-Specific Email & Multi-Tenant Isolation:** Dynamic customer sender mailbox connection (encrypted at rest), where reports are sent FROM the customer's account TO their designated recipient. Customer A cannot view or trigger Customer B's resources.

---

## 1. Quickstart

### Prerequisites
- Python 3.10+
- n8n (Cloud or local via `npx n8n` / Docker)

### Installation
```bash
cd poc-proj/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Start Backend
```bash
PYTHONPATH=. uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Interactive API Documentation: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

## 2. Pre-Seeded Sample Customers

The backend seeds two independent tenants on startup:
- **Customer A:** API Key `key_cust_alpha` (ID: `cust_alpha_001`)
- **Customer B:** API Key `key_cust_beta` (ID: `cust_beta_002`)

---

## 3. End-to-End Walkthrough via cURL

### Step 1: Connect Sender Mailbox for Customer A
```bash
curl -X POST http://127.0.0.1:8000/api/v1/connections/email \
  -H "X-API-Key: key_cust_alpha" \
  -H "Content-Type: application/json" \
  -d '{
    "provider": "smtp",
    "sender_email": "customerA@gmail.com",
    "app_password_or_token": "secret_app_password_alpha",
    "smtp_host": "smtp.gmail.com",
    "smtp_port": "587"
  }'
```

### Step 2: Submit Competitive Analysis Request (Customer A)
```bash
curl -X POST http://127.0.0.1:8000/api/v1/analyses \
  -H "X-API-Key: key_cust_alpha" \
  -H "Content-Type: application/json" \
  -d '{
    "target_company": "Ramco Systems",
    "target_url": "https://www.ramco.com",
    "competitor_1_name": "SAP SuccessFactors",
    "competitor_1_url": "https://www.sap.com/products/hcm.html",
    "competitor_2_name": "Workday",
    "competitor_2_url": "https://www.workday.com",
    "priorities": "Payroll, ERP, Multi-country compliance",
    "recipient_email": "managerA@clientcompany.com"
  }'
```
*Returns `analysis_id` with status `RESEARCHING`.*

### Step 3: Inspect Multi-Tenant Isolation
Customer B attempts to read Customer A's analysis:
```bash
curl -i -X GET http://127.0.0.1:8000/api/v1/analyses/<ANALYSIS_ID_FROM_CUSTOMER_A> \
  -H "X-API-Key: key_cust_beta"
```
*Returns `HTTP 403 Forbidden: Access Denied: You do not have permission to view another customer's analysis report.`*

### Step 4: Dispatch Email from Customer A's Mailbox
```bash
curl -X POST http://127.0.0.1:8000/api/v1/analyses/<ANALYSIS_ID>/send-email \
  -H "X-API-Key: key_cust_alpha"
```
*Dispatches email FROM `customerA@gmail.com` TO `managerA@clientcompany.com`.*

---

## 4. Reusable n8n Workflow Setup

1. Open n8n (`http://localhost:5678`).
2. Go to **Workflows** > **Import from File**.
3. Select `poc-proj/n8n/competitive_analysis_reusable_workflow.json`.
4. Activate the workflow. The webhook listens at:
   `http://localhost:5678/webhook/competitive-analysis`

---

## 5. Running Automated Isolation & Integration Tests

```bash
cd poc-proj/backend
PYTHONPATH=. python3 -m pytest tests/test_isolation.py -v
```
All tests verify:
- Authentication & customer resolution
- AES-256 / Fernet credential encryption at rest
- Reusable webhook parameterization
- Cross-tenant isolation (Customer A cannot access Customer B's jobs or credentials)
- Decoupled job status vs email status
# AI-Competitive-Analysis-Engine
