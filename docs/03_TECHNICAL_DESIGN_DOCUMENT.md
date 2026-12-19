# Technical Design Document (TDD)
## AI-Powered Competitive Analysis Engine with Multi-Tenant Workflow Integration

**System Version:** 1.0.0  
**Stack:** Python 3.12 (FastAPI, SQLAlchemy, Pydantic v2, AioSMTP, Fernet Crypto), n8n Workflow Engine, SQLite / PostgreSQL  

---

## 1. Architectural Overview & Component Boundaries

The system is decomposed into four distinct layers:

```mermaid
flowchart TD
    subgraph Presentation["1. API Layer (FastAPI)"]
        R_Conn["/api/v1/connections/*"]
        R_Ana["/api/v1/analyses/*"]
        R_Call["/api/v1/internal/callbacks/*"]
        M_Auth["Tenant Security Dependency (get_current_customer)"]
    end

    subgraph Service["2. Domain & Security Services"]
        S_Crypto["Cryptographic Service (Fernet AES-128-CBC / HMAC-SHA256)"]
        S_Mailer["Async SMTP Mailer Service (aiosmtplib)"]
        S_Workflow["Webhook Dispatcher Service (httpx)"]
    end

    subgraph Persistence["3. Persistence Layer (SQLAlchemy ORM)"]
        T_Cust[("customers")]
        T_Conn[("email_connections")]
        T_Jobs[("analysis_jobs")]
        T_Reps[("analysis_reports")]
    end

    subgraph Orchestration["4. External Orchestrator (n8n Engine)"]
        N_Flow["Single Reusable Workflow (HTTP Scrape -> Multi-Agent LLM -> Callback)"]
    end

    Presentation --> Service
    Service --> Persistence
    Presentation --> Persistence
    Service --> Orchestration
```

---

## 2. Detailed Data Models & Schema Design

### 2.1 Entity-Relationship Diagram (ERD)

```mermaid
erDiagram
    CUSTOMERS ||--o| EMAIL_CONNECTIONS : owns
    CUSTOMERS ||--o{ ANALYSIS_JOBS : initiates
    CUSTOMERS ||--o{ ANALYSIS_REPORTS : owns
    ANALYSIS_JOBS ||--o| ANALYSIS_REPORTS : generates

    CUSTOMERS {
        string id PK "UUID"
        string name "Customer organization name"
        string api_key UK "Client API Key"
        datetime created_at
    }

    EMAIL_CONNECTIONS {
        string id PK "UUID"
        string customer_id FK "References customers.id"
        string provider "smtp or gmail_oauth"
        string sender_email "Customer's personal mailbox address"
        text encrypted_credentials "AES-256 / Fernet ciphertext"
        string smtp_host "e.g. smtp.gmail.com"
        string smtp_port "e.g. 587"
        string status "ACTIVE, REVOKED, FAILED"
        datetime created_at
    }

    ANALYSIS_JOBS {
        string id PK "UUID"
        string customer_id FK "References customers.id"
        string target_company
        string target_url
        string competitor_1_name
        string competitor_1_url
        string competitor_2_name
        string competitor_2_url
        text priorities
        string recipient_email
        string status "QUEUED, RESEARCHING, ANALYZING, COMPLETED, FAILED"
        string email_status "NOT_SENT, SENDING, EMAIL_SENT, EMAIL_FAILED"
        text error_detail
        datetime created_at
        datetime updated_at
    }

    ANALYSIS_REPORTS {
        string id PK "UUID"
        string analysis_id FK "References analysis_jobs.id (1:1)"
        string customer_id FK "References customers.id"
        json report_json
        text report_markdown
        text report_html
        datetime created_at
    }
```

---

## 3. Cryptographic & Credential Management Subsystem

### 3.1 Fernet Key Derivation & Token Format
Customer mailbox passwords or OAuth refresh tokens are encrypted prior to database persistence:
- **Algorithm:** `cryptography.fernet.Fernet`
  - AES-128 in CBC mode with PKCS7 padding.
  - HMAC using SHA256 for integrity and authentication.
  - 128-bit initialization vector (IV) generated per encryption using `os.urandom()`.
- **Key Derivation:** Master key derived from `ENCRYPTION_KEY` environment variable.
- **Sanitization:** Database serialization never exposes plaintext passwords; API serialization exposes only metadata (`sender_email`, `provider`, `status`).

---

## 4. Multi-Agent Reasoning Pipeline (n8n Specification)

```mermaid
sequenceDiagram
    autonumber
    participant Fast as FastAPI /analyses
    participant Hook as n8n Webhook Node
    participant Scrape as Headless Scraper Nodes
    participant Clean as Evidence Normalizer Node
    participant Agent as Multi-Agent LLM Synthesizer
    participant Back as FastAPI /internal/callbacks

    Fast->>Hook: POST payload with analysis_id, URLs, priorities, callback_secret
    Hook->>Scrape: Spawn 3 concurrent requests (Target, Comp1, Comp2)
    Scrape-->>Clean: Aggregate raw HTML / text tokens
    Clean->>Clean: Strip DOM noise, extract text chunks up to 4,000 chars each
    Clean->>Agent: Feed standardized evidence chunks + strict schema prompt
    Agent->>Agent: Extract dimensions -> Fact-check URLs -> Synthesize SWOT & GTM Advice
    Agent-->>Back: POST /api/v1/internal/callbacks/workflow with JSON, HTML, Markdown
```

### 4.1 LLM Prompt Architecture & JSON Schema Enforcement
The synthesis agent enforces the following JSON contract:
```json
{
  "executive_summary": "string",
  "profiles": {
    "target": {"name": "string", "website": "string", "positioning": "string"},
    "competitor_1": {"name": "string", "website": "string", "positioning": "string"},
    "competitor_2": {"name": "string", "website": "string", "positioning": "string"}
  },
  "comparison_matrix": [
    {
      "dimension": "Pricing & Packaging | Key Differentiators | Target ICP",
      "target": "string",
      "comp1": "string",
      "comp2": "string"
    }
  ],
  "swot": {
    "strengths": ["string"],
    "weaknesses": ["string"],
    "opportunities": ["string"],
    "threats": ["string"]
  },
  "recommendations": ["string"],
  "verified_sources": ["string (valid URL)"]
}
```

---

## 5. Failure Modes, Resilience & Observability

### 5.1 Decoupled Status State Machine
Analysis generation and email delivery are intentionally decoupled:
- If n8n finishes and posts back the report, `job.status = "COMPLETED"`.
- If the user requests email delivery and SMTP authentication fails (e.g. invalid app password):
  - `job.email_status = "EMAIL_FAILED"`
  - `job.error_detail = "Email delivery failed: Authentication rejected"`
  - `job.status` remains `"COMPLETED"` so the report data is never lost.

### 5.2 Error Matrix
| Failure Scenario | Trigger Point | Error Code | System Action |
| :--- | :--- | :--- | :--- |
| **Missing API Key** | `GET /api/v1/analyses` | `401 Unauthorized` | Rejects before DB access |
| **Cross-Tenant Access** | `GET /api/v1/analyses/{id}` | `403 Forbidden` | Returns `"Access Denied: You do not have permission"` |
| **Missing Email Connection** | `POST /api/v1/analyses` | `400 Bad Request` | Demands sender connection first |
| **Premature Email Dispatch** | `POST .../send-email` | `400 Bad Request` | Cannot send until report is `COMPLETED` |
| **Scraper Timeout / 404** | n8n Scrape Nodes | Handled gracefully | Continues with available text; marks missing fields as `"UNAVAILABLE"` |
