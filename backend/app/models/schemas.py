from typing import Optional, Dict, Any, List
from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field

# Connection schemas
class EmailConnectionCreate(BaseModel):
    provider: str = Field(default="smtp", description="Provider type: smtp or gmail_oauth")
    sender_email: EmailStr = Field(..., description="Customer's connected sender email address")
    app_password_or_token: str = Field(..., description="Customer's SMTP app password or OAuth token")
    smtp_host: Optional[str] = "smtp.gmail.com"
    smtp_port: Optional[str] = "587"

class EmailConnectionResponse(BaseModel):
    id: str
    customer_id: str
    provider: str
    sender_email: str
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

# Research Source schema
class ResearchSourceResponse(BaseModel):
    id: str
    entity_name: str
    url: str
    page_type: str
    http_status: int
    scraped_snippet: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

# Analysis schemas
class AnalysisRequestCreate(BaseModel):
    target_company: str = Field(..., json_schema_extra={"example": "Ramco Systems"})
    target_url: str = Field(..., json_schema_extra={"example": "https://www.ramco.com"})
    competitor_1_name: str = Field(..., json_schema_extra={"example": "SAP SuccessFactors"})
    competitor_1_url: str = Field(..., json_schema_extra={"example": "https://www.sap.com/products/hcm.html"})
    competitor_2_name: str = Field(..., json_schema_extra={"example": "Workday"})
    competitor_2_url: str = Field(..., json_schema_extra={"example": "https://www.workday.com"})
    priorities: Optional[str] = Field(None, json_schema_extra={"example": "Payroll flexibility, global compliance, enterprise pricing"})
    recipient_email: EmailStr = Field(..., json_schema_extra={"example": "stakeholder@clientcompany.com"})

class AnalysisJobResponse(BaseModel):
    id: str
    customer_id: str
    target_company: str
    target_url: str
    competitor_1_name: str
    competitor_1_url: str
    competitor_2_name: str
    competitor_2_url: str
    priorities: Optional[str]
    recipient_email: str
    status: str
    email_status: str
    error_detail: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class ReportDetailResponse(BaseModel):
    report_json: Dict[str, Any]
    report_markdown: str
    report_html: str
    created_at: datetime

class AnalysisDetailResponse(AnalysisJobResponse):
    report: Optional[ReportDetailResponse] = None
    research_sources: List[ResearchSourceResponse] = []

# Internal n8n callback schema
class ResearchSourceInput(BaseModel):
    entity_name: str
    url: str
    page_type: str = "homepage"
    http_status: int = 200
    scraped_snippet: Optional[str] = None

class WorkflowCallbackPayload(BaseModel):
    analysis_id: str
    status: str # 'COMPLETED' or 'FAILED'
    error_detail: Optional[str] = None
    report_json: Optional[Dict[str, Any]] = None
    report_markdown: Optional[str] = None
    report_html: Optional[str] = None
    research_sources: Optional[List[ResearchSourceInput]] = None
