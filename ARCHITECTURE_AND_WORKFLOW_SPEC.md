# Competitive Analysis Workflow — Architecture & Implementation Blueprint

## 1. Executive Summary & Objective

This project implements an enterprise-grade Proof of Concept (PoC) for an **AI-Powered Competitive Analysis Engine** demonstrating two foundational capabilities:
1. **Backend–n8n Integration:** A robust Python (FastAPI) backend that triggers a single, reusable n8n workflow, passes parameterized customer requests, and durably tracks multi-stage workflow status and outputs.
2. **Customer-Specific Third-Party Account Integration & Multi-Tenant Isolation:** Connects each customer's distinct email account, using it dynamically as the sender when dispatching the generated report to an independent recipient address. Customer A cannot access Customer B's reports or use Customer B's email connection.

---

## 2. System Architecture & Component Interactions

```mermaid
flowchart TD
    subgraph Client["Client Tier (curl / Postman / SDK)"]
        C1["Customer A (Header: X-API-Key: key_cust_alpha)"]
        C2["Customer B (Header: X-API-Key: key_cust_beta)"]
    end

    subgraph Backend["FastAPI Backend Tier (Port 8000)"]
        M_Auth["Tenant Identification & Auth Middleware"]
        M_Crypto["AES-256-GCM / Fernet Cryptographic Service"]
        DB[("Database: PostgreSQL / SQLite\n- customers\n- email_connections\n- analysis_jobs\n- analysis_reports")]
        Router_Conn["Connection Router (/api/v1/connections)"]
        Router_Analysis["Analysis Router (/api/v1/analyses)"]
        Router_Callback["Internal Webhook Callback Router (/api/v1/internal/callbacks)"]
    end

    subgraph Orchestrator["n8n Workflow Engine (Single Reusable Workflow)"]
        N_Trigger["Webhook Trigger (POST /webhook/competitive-analysis)"]
        N_Scraper["Parallel Web Scraper & Context Extractor"]
        N_MultiAgent["Multi-Agent LLM Synthesis (Claude / Gemini)"]
        N_ReportGen["Dual Report Generator (JSON + Markdown + HTML)"]
        N_Callback["Callback Webhook Node (Notifies FastAPI)"]
        N_MailSender["Dynamic Sender Node (Customer's Own Mailbox)"]
    end

    subgraph Inboxes["Email Delivery Destinations"]
        R_Alpha["Recipient A: managerA@client.com\n(Sent FROM: customerA@gmail.com)"]
        R_Beta["Recipient B: managerB@client.com\n(Sent FROM: customerB@gmail.com)"]
    end

    C1 -->|Authenticated Request| M_Auth
    C2 -->|Authenticated Request| M_Auth

    M_Auth --> Router_Conn
    M_Auth --> Router_Analysis

    Router_Conn -->|Encrypt Credentials| M_Crypto --> DB
    Router_Analysis -->|Create Job & Read Config| DB
    Router_Analysis -->|Dispatch Trigger Payload| N_Trigger

    N_Trigger --> N_Scraper --> N_MultiAgent --> N_ReportGen
    N_ReportGen --> N_Callback -->|HTTP POST status & payload| Router_Callback
    Router_Callback --> DB

    N_ReportGen --> N_MailSender
    N_MailSender -->|Dynamic Credential A| R_Alpha
    N_MailSender -->|Dynamic Credential B| R_Beta
```

---

## 3. Multi-Agent Research Topology & Intelligence Patterns

Rather than relying on a single large prompt that risks hallucinating competitor facts and pricing, the workflow employs an orchestrated multi-agent pattern:

```mermaid
flowchart LR
    subgraph Inputs["Inputs"]
        T["Target Company & URL"]
        C1["Competitor 1 & URL"]
        C2["Competitor 2 & URL"]
    end

    subgraph Discovery["1. Discovery Subagents"]
        A_T["Agent Target: Web Scraper"]
        A_C1["Agent Comp1: Web Scraper"]
        A_C2["Agent Comp2: Web Scraper"]
    end

    subgraph Extraction["2. Dimension Extraction"]
        E_Pricing["Pricing & Packaging"]
        E_Features["Core Capabilities"]
        E_ICP["Target Audience & GTM"]
    end

    subgraph Verification["3. Verification & Critique"]
        V_Guard["Hallucination & URL Fact-Check Guard"]
    end

    subgraph Synthesis["4. Strategic Synthesis"]
        S_SWOT["SWOT & Gap Analysis Engine"]
        S_Recs["Actionable Strategic Recommendations"]
    end

    subgraph Output["5. Artifact Builder"]
        O_JSON["Structured JSON Model"]
        O_HTML["Executive HTML Email"]
    end

    T --> A_T
    C1 --> A_C1
    C2 --> A_C2

    A_T & A_C1 & A_C2 --> E_Pricing & E_Features & E_ICP
    E_Pricing & E_Features & E_ICP --> V_Guard
    V_Guard --> S_SWOT & S_Recs
    S_SWOT & S_Recs --> O_JSON & O_HTML
```

### Agent Roles & Specifications

| Agent Persona | Responsibility | Tooling / Prompt Discipline | Negative Constraints |
| :--- | :--- | :--- | :--- |
| **Target & Competitor Researchers** (3 Parallel Workers) | Scrape homepage, `/pricing`, `/features`, `/product`, and meta tags. | HTTP requests, HTML parser / Markdown cleaner. | Do not follow gated portals; retain exact page URL per snippet. |
| **Dimension Extraction Agent** | Normalize company data into standard taxonomy: ICP, pricing tiers, feature lists, taglines. | Zero-shot structured JSON extraction. | If pricing/metrics are not explicitly visible, record `"UNAVAILABLE"`. **Never invent numbers.** |
| **Fact-Verification Guard** | Ensure all factual claims are cited with valid URLs. | Cross-reference extractor output against raw page tokens. | Discard uncited feature claims. |
| **Strategic SWOT & Gap Agent** | Derive direct comparisons: strengths, vulnerabilities, unmet needs, market positioning. | Chain-of-Thought comparative prompt. | Distinguish between observed fact vs analytical deduction. |
| **Actionable Recommendations Agent** | Produce prioritized high-impact takeaways for the customer. | Strategic product marketing advisor framework. | Must be actionable and tailored to customer's stated priorities. |

---

## 4. Multi-Tenant Data Isolation & Customer Email Security

### 4.1 Strict Isolation Principles
1. **Never Trust Caller-Supplied Customer IDs:** The client cannot send a `customer_id` body parameter to dictate whose mailbox is used. Identity is resolved exclusively through authenticated API tokens (`X-API-Key` or Bearer JWT).
2. **Encrypted at Rest:** Connected email credentials (SMTP passwords, OAuth refresh tokens) are encrypted using **Fernet (AES-128-CBC + HMAC-SHA256)** or **AES-256-GCM**.
3. **Cross-Tenant Authorization Guards:** Every analysis retrieval and email trigger validates `job.customer_id == auth_user.id`. Any violation immediately rejects with `403 Forbidden`.
4. **Distinct Sender vs. Recipient:**
   - **Sender:** Always resolved server-side from the authenticated customer's connected account.
   - **Recipient:** The stakeholder address specified in the analysis payload (e.g. `cpo@investors.com`).

---

## 5. Job Lifecycle & State Machine

The assignment requires keeping analysis generation status independent of email delivery status.

```mermaid
stateDiagram-v2
    [*] --> QUEUED: POST /api/v1/analyses
    QUEUED --> RESEARCHING: Webhook received by n8n
    RESEARCHING --> ANALYZING: Web scraping finished
    ANALYZING --> COMPLETED: Report synthesized & stored
    ANALYZING --> FAILED: LLM or Scraper exception

    state EmailState {
        [*] --> NOT_SENT
        NOT_SENT --> SENDING: POST /api/v1/analyses/{id}/send-email
        SENDING --> EMAIL_SENT: Mailbox delivered
        SENDING --> EMAIL_FAILED: Auth / SMTP rejected
    }
```

---

## 6. Database Schema Definition

```sql
CREATE TABLE customers (
    id VARCHAR(36) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    api_key_hash VARCHAR(128) NOT NULL UNIQUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE email_connections (
    id VARCHAR(36) PRIMARY KEY,
    customer_id VARCHAR(36) NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    provider VARCHAR(20) NOT NULL, -- 'smtp', 'gmail_oauth'
    sender_email VARCHAR(255) NOT NULL,
    encrypted_credentials TEXT NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE analysis_jobs (
    id VARCHAR(36) PRIMARY KEY,
    customer_id VARCHAR(36) NOT NULL REFERENCES customers(id),
    target_company VARCHAR(255) NOT NULL,
    target_url VARCHAR(500) NOT NULL,
    competitor_1_name VARCHAR(255) NOT NULL,
    competitor_1_url VARCHAR(500) NOT NULL,
    competitor_2_name VARCHAR(255) NOT NULL,
    competitor_2_url VARCHAR(500) NOT NULL,
    priorities TEXT,
    recipient_email VARCHAR(255) NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'QUEUED',
    email_status VARCHAR(30) NOT NULL DEFAULT 'NOT_SENT',
    error_detail TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE analysis_reports (
    id VARCHAR(36) PRIMARY KEY,
    analysis_id VARCHAR(36) NOT NULL UNIQUE REFERENCES analysis_jobs(id) ON DELETE CASCADE,
    customer_id VARCHAR(36) NOT NULL REFERENCES customers(id),
    report_json JSONB NOT NULL,
    report_markdown TEXT NOT NULL,
    report_html TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

---

## 7. API Specification (FastAPI)

| Method | Endpoint | Description | Auth Required |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/connections/email` | Connect and securely encrypt sender mailbox credentials | Yes |
| `GET` | `/api/v1/connections/email` | View active sender connection status (credentials masked) | Yes |
| `POST` | `/api/v1/analyses` | Submit competitive analysis request and trigger n8n | Yes |
| `GET` | `/api/v1/analyses/{id}` | Inspect analysis status and read generated report | Yes |
| `POST` | `/api/v1/analyses/{id}/send-email` | Deliver report to recipient using customer's own sender | Yes |
| `POST` | `/api/v1/internal/callbacks/workflow`| Webhook callback endpoint for n8n status updates | Internal Signature / Token |

---

## 8. Verification & Demonstration Test Matrix

1. **Demonstration 1 (Happy Path Customer A):**
   - Customer A (`cust_alpha`) connects `customerA@gmail.com`.
   - Submits analysis for Product A vs Comp1 & Comp2 with recipient `stakeholderA@example.com`.
   - Reusable n8n workflow executes, generates report with verified URLs, and sends FROM `customerA@gmail.com` TO `stakeholderA@example.com`.
2. **Demonstration 2 (Happy Path Customer B):**
   - Customer B (`cust_beta`) connects `customerB@gmail.com`.
   - Submits analysis for Product B vs CompX & CompY with recipient `stakeholderB@example.com`.
   - Runs through the exact same workflow; email sent FROM `customerB@gmail.com` TO `stakeholderB@example.com`.
3. **Demonstration 3 (Security & Multi-Tenant Isolation Guard):**
   - Customer A attempts `GET /api/v1/analyses/{id_of_customer_b}` or trigger email on Customer B's job.
   - Backend returns `403 Forbidden: Cross-tenant access denied`.
4. **Demonstration 4 (Failure Scenarios):**
   - **Research Failure:** Target URL unreachable -> Job status transitions to `FAILED` with explicit error detail.
   - **Email Failure:** Report generated (`status: COMPLETED`), but SMTP credentials invalid -> `email_status: EMAIL_FAILED`. Demonstrates decouple of report generation and delivery.
