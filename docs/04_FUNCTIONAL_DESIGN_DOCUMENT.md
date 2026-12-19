# Functional Design Document (FDD)
## AI-Powered Competitive Analysis Engine with Multi-Tenant Workflow Integration

**System Version:** 1.0.0  
**Status:** Complete Specification & Verified Implementation  

---

## 1. Subsystem Functional Breakdown

The Competitive Analysis Engine comprises five functional modules:

```mermaid
flowchart LR
    M1["Module 1: Tenant Identity & Mailbox Manager"]
    M2["Module 2: Analysis Job Orchestrator"]
    M3["Module 3: Reusable n8n Pipeline & Multi-Agent Synthesizer"]
    M4["Module 4: Internal Secure Callback Receiver"]
    M5["Module 5: Dynamic Sender Delivery Engine"]

    M1 --> M2 --> M3 --> M4 --> M5
```

---

## 2. Module Specifications

### Module 1: Tenant Identity & Sender Mailbox Management
- **Endpoint:** `POST /api/v1/connections/email`
  - **Inputs:** `provider`, `sender_email`, `app_password_or_token`, `smtp_host`, `smtp_port`
  - **Function:** Resolves customer identity from `X-API-Key`. Encrypts credentials with Fernet symmetric cipher. Upserts `EmailConnection` record.
  - **Outputs:** `201 Created` with sanitized connection metadata (no secrets returned).
- **Endpoint:** `GET /api/v1/connections/email`
  - **Function:** Returns current active sender connection status.

---

### Module 2: Competitive Analysis Job Orchestrator
- **Endpoint:** `POST /api/v1/analyses`
  - **Preconditions:** Authenticated customer must possess an active `EmailConnection`.
  - **Function:**
    1. Validates company URLs and recipient email.
    2. Creates persistent `AnalysisJob` row with `status="QUEUED"`.
    3. Queues asynchronous background task to call n8n webhook.
    4. Transitions `status="RESEARCHING"`.
  - **Outputs:** `201 Created` with `analysis_id`, `status="RESEARCHING"`, `email_status="NOT_SENT"`.

---

### Module 3: Reusable n8n Orchestration Pipeline
- **Webhook Listener:** `POST /webhook/competitive-analysis`
- **Execution Workflow:**
  1. **Normalize Payload:** Validates analysis ID, customer ID, URLs, and callback token.
  2. **Parallel Scrape:** Concurrently fetches Target URL, Competitor 1 URL, Competitor 2 URL.
  3. **Multi-Agent Synthesizer:**
     - Cleans DOM tokens and normalizes text.
     - Synthesizes Executive Summary, Competitor Matrix, SWOT analysis, Prioritized Recommendations, and Verified Source URLs.
     - Formats dual artifacts: structured JSON and executive HTML/Markdown.
  4. **Callback Node:** Dispatches HTTP POST to backend internal callback endpoint.

---

### Module 4: Internal Secure Callback Receiver
- **Endpoint:** `POST /api/v1/internal/callbacks/workflow`
  - **Security:** Validates `X-Callback-Secret` header matches `INTERNAL_CALLBACK_SECRET`.
  - **Function:**
    1. Locates `AnalysisJob` by `analysis_id`.
    2. If payload status is `FAILED`: updates `job.status="FAILED"` and saves `error_detail`.
    3. If payload status is `COMPLETED`: updates `job.status="COMPLETED"` and creates/updates `AnalysisReport` with JSON, Markdown, and HTML.
  - **Outputs:** `200 OK`.

---

### Module 5: Dynamic Sender Delivery Engine
- **Endpoint:** `POST /api/v1/analyses/{id}/send-email`
  - **Security Check:** Verifies `job.customer_id == authenticated_customer.id`. Rejects cross-tenant callers with `403 Forbidden`.
  - **Precondition:** `job.status == "COMPLETED"` and report exists.
  - **Function:**
    1. Fetches caller's `EmailConnection`.
    2. Decrypts mailbox credentials in memory.
    3. Constructs MIME multipart email (plain text Markdown + styled HTML).
    4. Connects via async SMTP to customer's mailbox (`smtp.gmail.com:587`).
    5. Transmits message FROM `connection.sender_email` TO `job.recipient_email`.
    6. Updates `job.email_status="EMAIL_SENT"`.
    7. If SMTP fails: sets `job.email_status="EMAIL_FAILED"`, stores error detail, keeps `job.status="COMPLETED"`.
