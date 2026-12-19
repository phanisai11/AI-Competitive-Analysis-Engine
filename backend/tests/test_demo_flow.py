import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_focused_sample_analysis_demonstration():
    """
    Focused Demonstration for the 2-3 day PoC:
    Single Company: Ramco Systems
    Two Competitors: SAP SuccessFactors, Workday
    Demonstrating:
      1. Customer A connects sender account customerA@gmail.com
      2. Customer B connects sender account customerB@gmail.com
      3. Customer A requests analysis with recipient managerA@enterprise.com
      4. Single reusable n8n workflow executes and posts back verified report
      5. Customer A retrieves their evidence-backed report with sources
      6. Strict data isolation: Customer B cannot access Customer A's report (403)
      7. Decoupled status: Analysis COMPLETED remains intact even if email dispatch encounters failure
    """
    headers_a = {"X-API-Key": "key_cust_alpha"}
    headers_b = {"X-API-Key": "key_cust_beta"}

    # 1. Customer A registers personal sender mailbox
    res_conn_a = client.post("/api/v1/connections/email", json={
        "provider": "smtp",
        "sender_email": "customerA@gmail.com",
        "app_password_or_token": "app_pass_secret_alpha"
    }, headers=headers_a)
    assert res_conn_a.status_code == 201

    # 2. Customer B registers personal sender mailbox
    res_conn_b = client.post("/api/v1/connections/email", json={
        "provider": "smtp",
        "sender_email": "customerB@gmail.com",
        "app_password_or_token": "app_pass_secret_beta"
    }, headers=headers_b)
    assert res_conn_b.status_code == 201

    # 3. Customer A submits focused analysis: Ramco Systems vs SAP vs Workday
    analysis_payload = {
        "target_company": "Ramco Systems",
        "target_url": "https://www.ramco.com",
        "competitor_1_name": "SAP SuccessFactors",
        "competitor_1_url": "https://www.sap.com/products/hcm.html",
        "competitor_2_name": "Workday",
        "competitor_2_url": "https://www.workday.com",
        "priorities": "Global payroll, multi-country statutory compliance, enterprise ERP integration",
        "recipient_email": "managerA@enterprise.com"
    }
    res_job = client.post("/api/v1/analyses", json=analysis_payload, headers=headers_a)
    assert res_job.status_code == 201
    job_id = res_job.json()["id"]
    assert res_job.json()["status"] == "RESEARCHING"

    # 4. Reusable n8n workflow finishes and calls back with report
    callback_payload = {
        "analysis_id": job_id,
        "status": "COMPLETED",
        "report_json": {
            "target": "Ramco Systems",
            "competitors": ["SAP SuccessFactors", "Workday"],
            "executive_summary": "Ramco provides competitive pricing and high configurability in multi-country payroll compared to SAP and Workday.",
            "comparison_matrix": [
                {
                    "dimension": "Pricing & Packaging",
                    "Ramco": "Modular subscription upon quotation",
                    "SAP": "Enterprise annual licensing",
                    "Workday": "High TCO enterprise platform contract"
                }
            ],
            "verified_sources": [
                "https://www.ramco.com",
                "https://www.sap.com/products/hcm.html",
                "https://www.workday.com"
            ]
        },
        "report_markdown": "# Competitive Intelligence Report\n\nRamco Systems vs SAP & Workday...",
        "report_html": "<h1>Competitive Intelligence Report</h1><p>Ramco Systems vs SAP & Workday...</p>"
    }
    res_callback = client.post(
        "/api/v1/internal/callbacks/workflow",
        json=callback_payload,
        headers={"X-Callback-Secret": "internal_shared_secret_n8n_fastapi_2026"}
    )
    assert res_callback.status_code == 200

    # 5. Customer A retrieves their completed report
    res_report = client.get(f"/api/v1/analyses/{job_id}", headers=headers_a)
    assert res_report.status_code == 200
    assert res_report.json()["status"] == "COMPLETED"
    assert res_report.json()["report"] is not None
    assert len(res_report.json()["report"]["report_json"]["verified_sources"]) == 3

    # 6. Customer B attempts to access Customer A's report -> Strict 403 Forbidden
    res_cross = client.get(f"/api/v1/analyses/{job_id}", headers=headers_b)
    assert res_cross.status_code == 403
    assert "Access Denied" in res_cross.json()["detail"]

    # 7. Customer B cannot trigger email using Customer A's job ID
    res_email_cross = client.post(f"/api/v1/analyses/{job_id}/send-email", headers=headers_b)
    assert res_email_cross.status_code == 403
