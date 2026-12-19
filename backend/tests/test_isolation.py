import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_missing_api_key_unauthorized():
    response = client.get("/api/v1/connections/email")
    assert response.status_code == 401
    assert "Missing X-API-Key header" in response.json()["detail"]

def test_customer_isolation_and_workflow():
    # 1. Customer A connects their sender email
    headers_a = {"X-API-Key": "key_cust_alpha"}
    conn_payload_a = {
        "provider": "smtp",
        "sender_email": "customerA@gmail.com",
        "app_password_or_token": "app_pass_secret_a",
        "smtp_host": "smtp.gmail.com",
        "smtp_port": "587"
    }
    r_conn_a = client.post("/api/v1/connections/email", json=conn_payload_a, headers=headers_a)
    assert r_conn_a.status_code == 201
    assert r_conn_a.json()["sender_email"] == "customerA@gmail.com"

    # 2. Customer B connects their sender email
    headers_b = {"X-API-Key": "key_cust_beta"}
    conn_payload_b = {
        "provider": "smtp",
        "sender_email": "customerB@gmail.com",
        "app_password_or_token": "app_pass_secret_b",
        "smtp_host": "smtp.gmail.com",
        "smtp_port": "587"
    }
    r_conn_b = client.post("/api/v1/connections/email", json=conn_payload_b, headers=headers_b)
    assert r_conn_b.status_code == 201
    assert r_conn_b.json()["sender_email"] == "customerB@gmail.com"

    # 3. Customer A submits an analysis
    analysis_payload_a = {
        "target_company": "Ramco Systems",
        "target_url": "https://www.ramco.com",
        "competitor_1_name": "SAP SuccessFactors",
        "competitor_1_url": "https://www.sap.com/products/hcm.html",
        "competitor_2_name": "Workday",
        "competitor_2_url": "https://www.workday.com",
        "priorities": "Payroll, ERP, Multi-country compliance",
        "recipient_email": "managerA@clientcompany.com"
    }
    r_analysis_a = client.post("/api/v1/analyses", json=analysis_payload_a, headers=headers_a)
    assert r_analysis_a.status_code == 201
    job_a_id = r_analysis_a.json()["id"]

    # 4. STRICT ISOLATION CHECK: Customer B tries to inspect Customer A's job -> MUST FAIL 403
    r_forbidden = client.get(f"/api/v1/analyses/{job_a_id}", headers=headers_b)
    assert r_forbidden.status_code == 403
    assert "Access Denied" in r_forbidden.json()["detail"]

    # 5. Customer A can inspect their own job
    r_allowed = client.get(f"/api/v1/analyses/{job_a_id}", headers=headers_a)
    assert r_allowed.status_code == 200
    assert r_allowed.json()["id"] == job_a_id

    # 6. Simulate n8n workflow callback delivering analysis report
    callback_payload = {
        "analysis_id": job_a_id,
        "status": "COMPLETED",
        "report_json": {
            "executive_summary": "Ramco maintains advantages in multi-country payroll integration.",
            "competitor_matrix": [
                {"dimension": "Pricing", "Ramco": "Custom Tiered", "SAP": "Enterprise Annual", "Workday": "Enterprise Quote"}
            ],
            "verified_sources": ["https://www.ramco.com", "https://www.sap.com", "https://www.workday.com"]
        },
        "report_markdown": "# Competitive Intelligence Report\n\nRamco demonstrates strong payroll capabilities.",
        "report_html": "<h1>Competitive Intelligence Report</h1><p>Ramco demonstrates strong payroll capabilities.</p>"
    }
    r_callback = client.post(
        "/api/v1/internal/callbacks/workflow",
        json=callback_payload,
        headers={"X-Callback-Secret": "internal_shared_secret_n8n_fastapi_2026"}
    )
    assert r_callback.status_code == 200

    # 7. Customer A checks completed report
    r_updated = client.get(f"/api/v1/analyses/{job_a_id}", headers=headers_a)
    assert r_updated.json()["status"] == "COMPLETED"
    assert r_updated.json()["report"] is not None
    assert "Ramco" in r_updated.json()["report"]["report_markdown"]
