import os
import json
from datetime import datetime
from app.core.database import SessionLocal, Base, engine
from app.core.security import encrypt_secret
from app.models.domain import (
    Customer,
    EmailConnection,
    AnalysisJob,
    ResearchSource,
    AnalysisReport,
    AuditLog
)

def run_synthetic_seed():
    print("="*80)
    print("INITIALIZING LOCAL DATABASE & REALISTIC SYNTHETIC FLOW SEEDING")
    print("="*80)

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # Clean existing rows for a clean deterministic seed demonstration
        db.query(AuditLog).delete()
        db.query(AnalysisReport).delete()
        db.query(ResearchSource).delete()
        db.query(AnalysisJob).delete()
        db.query(EmailConnection).delete()
        db.query(Customer).delete()
        db.commit()

        # ----------------------------------------------------------------------
        # 1. Create Tenant A (Alpha) and Tenant B (Beta)
        # ----------------------------------------------------------------------
        cust_a = Customer(
            id="cust_alpha_001",
            name="Alpha Strategic Holdings",
            api_key="key_cust_alpha"
        )
        cust_b = Customer(
            id="cust_beta_002",
            name="Beta Enterprise Tech",
            api_key="key_cust_beta"
        )
        db.add_all([cust_a, cust_b])
        db.commit()
        print("✓ Created Tenants: Customer Alpha (cust_alpha_001) & Customer Beta (cust_beta_002)")

        # ----------------------------------------------------------------------
        # 2. Connect Isolated Sender Mailboxes with Fernet Encryption
        # ----------------------------------------------------------------------
        conn_a = EmailConnection(
            id="conn_alpha_001",
            customer_id=cust_a.id,
            provider="smtp",
            sender_email="customerA@gmail.com",
            encrypted_credentials=encrypt_secret("alpha_app_password_secret_16char"),
            smtp_host="smtp.gmail.com",
            smtp_port="587",
            status="ACTIVE"
        )
        conn_b = EmailConnection(
            id="conn_beta_002",
            customer_id=cust_b.id,
            provider="smtp",
            sender_email="customerB@gmail.com",
            encrypted_credentials=encrypt_secret("beta_app_password_secret_16char"),
            smtp_host="smtp.gmail.com",
            smtp_port="587",
            status="ACTIVE"
        )
        db.add_all([conn_a, conn_b])
        db.add(AuditLog(
            customer_id=cust_a.id,
            action="EMAIL_CONNECTION_REGISTERED",
            resource_id=conn_a.id,
            details={"sender_email": "customerA@gmail.com", "provider": "smtp"}
        ))
        db.add(AuditLog(
            customer_id=cust_b.id,
            action="EMAIL_CONNECTION_REGISTERED",
            resource_id=conn_b.id,
            details={"sender_email": "customerB@gmail.com", "provider": "smtp"}
        ))
        db.commit()
        print("✓ Connected & Encrypted Mailboxes: Customer A -> customerA@gmail.com | Customer B -> customerB@gmail.com")

        # ----------------------------------------------------------------------
        # 3. Customer A initiates Competitive Analysis: Ramco Systems vs SAP vs Workday
        # ----------------------------------------------------------------------
        job_a = AnalysisJob(
            id="job_ramco_vs_sap_workday_001",
            customer_id=cust_a.id,
            target_company="Ramco Systems",
            target_url="https://www.ramco.com",
            competitor_1_name="SAP SuccessFactors",
            competitor_1_url="https://www.sap.com/products/hcm.html",
            competitor_2_name="Workday",
            competitor_2_url="https://www.workday.com",
            priorities="Global payroll, statutory compliance across APAC/Middle East, ERP modularity",
            recipient_email="managerA@enterprise-client.com",
            status="COMPLETED",
            email_status="NOT_SENT"
        )
        db.add(job_a)
        db.commit()
        print("✓ Created Analysis Job A (Ramco vs SAP & Workday)")

        # ----------------------------------------------------------------------
        # 4. Correlate Verified Research Sources (Simulating n8n Scrape Workers)
        # ----------------------------------------------------------------------
        sources_a = [
            ResearchSource(
                analysis_id=job_a.id,
                entity_name="Ramco Systems",
                url="https://www.ramco.com/payroll-software",
                page_type="product",
                http_status=200,
                scraped_snippet="Ramco Global Payroll powers multi-country compliance across 100+ countries with automated tax engines."
            ),
            ResearchSource(
                analysis_id=job_a.id,
                entity_name="Ramco Systems",
                url="https://www.ramco.com/pricing",
                page_type="pricing",
                http_status=200,
                scraped_snippet="Modular per-employee per-month pricing based on selected statutory geographies and cloud deployment tier."
            ),
            ResearchSource(
                analysis_id=job_a.id,
                entity_name="SAP SuccessFactors",
                url="https://www.sap.com/products/hcm.html",
                page_type="product",
                http_status=200,
                scraped_snippet="SAP SuccessFactors Employee Central provides unified core HR, global benefits, and deep integration into SAP S/4HANA ERP."
            ),
            ResearchSource(
                analysis_id=job_a.id,
                entity_name="Workday",
                url="https://www.workday.com/en-us/products/human-capital-management.html",
                page_type="product",
                http_status=200,
                scraped_snippet="Workday Human Capital Management is a single cloud platform built on an object-based in-memory architecture."
            )
        ]
        db.add_all(sources_a)
        db.commit()
        print(f"✓ Associated {len(sources_a)} Verified Research Sources with Job A")

        # ----------------------------------------------------------------------
        # 5. Store Multi-Agent Synthesized Report (JSON + HTML + Markdown)
        # ----------------------------------------------------------------------
        report_data = {
            "metadata": {
                "analysis_id": job_a.id,
                "target": "Ramco Systems",
                "competitors": ["SAP SuccessFactors", "Workday"],
                "generated_at": datetime.utcnow().isoformat(),
                "strategic_priorities": job_a.priorities
            },
            "executive_summary": (
                "Ramco Systems occupies a strong challenger position in multi-country payroll and specialized ERP integration, "
                "particularly in APAC and Middle East markets where complex local statutory requirements create friction for "
                "larger US-centric incumbents like Workday and SAP. While SAP and Workday dominate Fortune 500 core HR, Ramco "
                "delivers a significantly lower TCO and faster time-to-compliance for regional and multinational organizations."
            ),
            "comparison_matrix": [
                {
                    "dimension": "Pricing & Packaging",
                    "target_ramco": "Modular per-employee/month tier; pricing upon regional quotation",
                    "comp_sap": "Enterprise annual licensing tied to S/4HANA bundle; high consulting costs",
                    "comp_workday": "Premium multi-year fixed subscription; significant mandatory partner implementation fees",
                    "source_verification": "https://www.ramco.com/pricing"
                },
                {
                    "dimension": "Global Payroll & Compliance",
                    "target_ramco": "Native statutory localization across 100+ countries with in-house regulatory updates",
                    "comp_sap": "Global localization via Employee Central Payroll + third-party country adapters",
                    "comp_workday": "Native for US/UK/Canada/France; relies heavily on Workday Cloud Connect partners for APAC",
                    "source_verification": "https://www.ramco.com/payroll-software"
                },
                {
                    "dimension": "Target Customer (ICP)",
                    "target_ramco": "Mid-to-Large Multinationals with heavy operational or manufacturing presence in Asia/Middle East",
                    "comp_sap": "Global Fortune 2000 conglomerates with existing SAP ERP footprints",
                    "comp_workday": "Enterprises seeking top-tier cloud employee experience and centralized HR analytics",
                    "source_verification": "https://www.workday.com"
                }
            ],
            "swot_analysis": {
                "strengths": [
                    "Native payroll engine with in-depth Asian and Middle Eastern statutory compliance rules.",
                    "Modular architecture allowing customers to adopt payroll without overhauling core ERP.",
                    "Cost-effective deployment timelines averaging 4–6 months vs 12–18 months for Tier-1 incumbents."
                ],
                "weaknesses": [
                    "Lower brand awareness in North American and European enterprise C-suites.",
                    "Ecosystem of certified third-party implementation partners is smaller than SAP/Workday."
                ],
                "opportunities": [
                    "Target enterprise customers frustrated by high Workday implementation overruns for APAC subsidiaries.",
                    "Position as a specialized multi-country 'Two-Tier ERP Payroll Layer' alongside existing corporate Workday/SAP instances."
                ],
                "threats": [
                    "Aggressive discounting by SAP and Workday when bundling HCM into broader cloud platform agreements."
                ]
            },
            "actionable_recommendations": [
                "1. Focus GTM collateral on 'Two-Tier Payroll' positioning—do not attempt to replace Workday core HR, but handle regional payroll edge cases.",
                "2. Publish transparent regional compliance SLA guarantees highlighting automated IRDAI, EPFO, and regional tax law updates.",
                "3. Offer fixed-bid implementation packages to counter the major buyer anxiety of incumbent cost-overruns."
            ],
            "verified_sources": [
                "https://www.ramco.com/payroll-software",
                "https://www.ramco.com/pricing",
                "https://www.sap.com/products/hcm.html",
                "https://www.workday.com/en-us/products/human-capital-management.html"
            ]
        }

        markdown_body = f"""# Competitive Intelligence Report: Ramco Systems vs SAP & Workday

**Analysis Identifier:** `{job_a.id}`  
**Client Organization:** `{cust_a.name}`  
**Delivery Destination:** `{job_a.recipient_email}`  
**Connected Sender:** `{conn_a.sender_email}`  

---

## 1. Executive Summary
{report_data['executive_summary']}

---

## 2. Comparative Feature & Market Matrix

| Dimension | Ramco Systems | SAP SuccessFactors | Workday |
| :--- | :--- | :--- | :--- |
| **Pricing & Packaging** | Modular subscription upon quotation | Enterprise annual S/4HANA bundle | Premium multi-year fixed subscription |
| **Global Payroll** | Native in 100+ countries (strong APAC/ME) | Native core + regional partners | Native in US/UK/CA/FR; partner connect in APAC |
| **Target ICP** | Mid-to-Large Multinationals in Asia/ME | Global Fortune 2000 conglomerates | Enterprise cloud-first organizations |

---

## 3. SWOT & Strategic Gap Synthesis
- **Strengths:** Native statutory localization, lower TCO, agile implementation.
- **Weaknesses:** Lower North American brand equity, smaller global partner network.
- **Opportunities:** 'Two-Tier' regional payroll layer for existing SAP/Workday corporate hubs.
- **Threats:** Incumbent ecosystem bundling.

---

## 4. Prioritized Strategic Recommendations
1. Lead with Two-Tier Payroll co-existence positioning.
2. Highlight localized statutory speed and automated regulatory compliance.
3. Market fixed-fee transparent onboarding packages.

---

## 5. Verified Source Citations
- [Ramco Global Payroll Software](https://www.ramco.com/payroll-software)
- [Ramco Pricing & Deployment](https://www.ramco.com/pricing)
- [SAP SuccessFactors HCM](https://www.sap.com/products/hcm.html)
- [Workday Human Capital Management](https://www.workday.com/en-us/products/human-capital-management.html)
"""

        html_body = f"""<div style="font-family: Arial, sans-serif; color: #1e293b; max-width: 720px; margin: 0 auto; padding: 24px; border: 1px solid #e2e8f0; border-radius: 8px;">
<div style="background-color: #0f172a; padding: 16px; border-radius: 6px; color: #ffffff; margin-bottom: 20px;">
  <h2 style="margin: 0; font-size: 20px;">AI Competitive Intelligence Briefing</h2>
  <p style="margin: 4px 0 0 0; font-size: 13px; color: #94a3b8;">Subject: Ramco Systems vs SAP SuccessFactors vs Workday</p>
</div>
<p><strong>Prepared for:</strong> {job_a.recipient_email}</p>
<p><strong>Dispatched from:</strong> {conn_a.sender_email}</p>
<hr style="border: none; border-top: 1px solid #e2e8f0; margin: 16px 0;" />
<h3 style="color: #1e293b;">Executive Summary</h3>
<p style="background-color: #f8fafc; padding: 14px; border-left: 4px solid #2563eb; line-height: 1.5;">{report_data['executive_summary']}</p>
<h3 style="color: #1e293b;">Actionable Recommendations</h3>
<ol>
  <li><strong>Two-Tier Payroll:</strong> Position Ramco alongside corporate SAP/Workday rather than demanding rip-and-replace.</li>
  <li><strong>Localization Velocity:</strong> Emphasize native tax engines across 100+ countries.</li>
  <li><strong>Fixed TCO:</strong> Attack incumbent implementation budget-overruns with transparent fixed onboarding.</li>
</ol>
<h3 style="color: #1e293b;">Verified Sources</h3>
<ul>
  <li><a href="https://www.ramco.com/payroll-software">https://www.ramco.com/payroll-software</a></li>
  <li><a href="https://www.sap.com/products/hcm.html">https://www.sap.com/products/hcm.html</a></li>
  <li><a href="https://www.workday.com">https://www.workday.com</a></li>
</ul>
</div>"""

        report = AnalysisReport(
            id="rep_ramco_001",
            analysis_id=job_a.id,
            customer_id=cust_a.id,
            report_json=report_data,
            report_markdown=markdown_body,
            report_html=html_body
        )
        db.add(report)
        db.add(AuditLog(
            customer_id=cust_a.id,
            action="REPORT_GENERATED_AND_STORED",
            resource_id=job_a.id,
            details={"sources_count": len(sources_a), "sections": ["executive_summary", "comparison_matrix", "swot", "recommendations"]}
        ))
        db.commit()
        print("✓ Persisted Analysis Report (JSON schema + Markdown + HTML)")

        print("="*80)
        print("DATABASE SEEDING COMPLETE WITH FULLY CORRELATED RELATIONS")
        print("="*80)

    finally:
        db.close()

if __name__ == "__main__":
    run_synthetic_seed()
