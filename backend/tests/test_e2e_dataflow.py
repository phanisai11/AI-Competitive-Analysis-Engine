import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal
from app.models.domain import Customer, EmailConnection, AnalysisJob, ResearchSource, AnalysisReport, AuditLog
from app.seed_synthetic import run_synthetic_seed

client = TestClient(app)

def test_full_e2e_dataflow_and_correlations():
    """
    Validates complete dataflow:
    1. Re-seeds realistic synthetic flow in local SQLite database.
    2. Verifies table relationships and foreign key integrity.
    3. Validates API input-to-output retrieval:
       - Customer A can fetch their completed report with research sources.
       - Customer B cannot fetch Customer A's report (403 Forbidden).
    4. Validates audit log trail records cross-tenant security events.
    """
    run_synthetic_seed()
    db = SessionLocal()

    try:
        # Check DB correlation directly
        cust_a = db.query(Customer).filter(Customer.id == "cust_alpha_001").first()
        assert cust_a is not None
        assert cust_a.email_connection is not None
        assert cust_a.email_connection.sender_email == "customerA@gmail.com"
        
        job_a = cust_a.analyses[0]
        assert job_a.target_company == "Ramco Systems"
        assert len(job_a.research_sources) == 4
        assert job_a.report is not None
        assert "Two-Tier" in job_a.report.report_markdown

        # Verify API level dataflow
        headers_a = {"X-API-Key": cust_a.api_key}
        headers_b = {"X-API-Key": "key_cust_beta"}

        # 1. Input: GET /api/v1/analyses/{id}
        res_a = client.get(f"/api/v1/analyses/{job_a.id}", headers=headers_a)
        assert res_a.status_code == 200
        data_a = res_a.json()

        # Output verification
        assert data_a["id"] == job_a.id
        assert data_a["status"] == "COMPLETED"
        assert len(data_a["research_sources"]) == 4
        assert data_a["research_sources"][0]["http_status"] == 200
        assert "verified_sources" in data_a["report"]["report_json"]

        # 2. Strict Security: Customer B cannot query Job A
        res_b = client.get(f"/api/v1/analyses/{job_a.id}", headers=headers_b)
        assert res_b.status_code == 403

        # 3. Check Audit Logs: Verify CROSS_TENANT_ACCESS_BLOCKED was recorded
        blocked_log = db.query(AuditLog).filter(
            AuditLog.customer_id == "cust_beta_002",
            AuditLog.action == "CROSS_TENANT_ACCESS_BLOCKED"
        ).first()
        assert blocked_log is not None
        assert blocked_log.resource_id == job_a.id

    finally:
        db.close()
