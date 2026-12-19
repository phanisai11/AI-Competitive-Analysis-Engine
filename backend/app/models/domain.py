import uuid
from datetime import datetime
from sqlalchemy import Column, String, Text, DateTime, ForeignKey, JSON, Integer
from sqlalchemy.orm import relationship
from app.core.database import Base

def generate_uuid():
    return str(uuid.uuid4())

class Customer(Base):
    __tablename__ = "customers"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(100), nullable=False)
    api_key = Column(String(100), unique=True, index=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    email_connection = relationship("EmailConnection", back_populates="customer", uselist=False, cascade="all, delete-orphan")
    analyses = relationship("AnalysisJob", back_populates="customer", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="customer", cascade="all, delete-orphan")

class EmailConnection(Base):
    __tablename__ = "email_connections"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    customer_id = Column(String(36), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, unique=True)
    provider = Column(String(20), nullable=False) # 'smtp' or 'gmail_oauth'
    sender_email = Column(String(255), nullable=False)
    encrypted_credentials = Column(Text, nullable=False)
    smtp_host = Column(String(255), default="smtp.gmail.com")
    smtp_port = Column(String(10), default="587")
    status = Column(String(20), default="ACTIVE")
    created_at = Column(DateTime, default=datetime.utcnow)

    customer = relationship("Customer", back_populates="email_connection")

class AnalysisJob(Base):
    __tablename__ = "analysis_jobs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    customer_id = Column(String(36), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    
    target_company = Column(String(255), nullable=False)
    target_url = Column(String(500), nullable=False)
    competitor_1_name = Column(String(255), nullable=False)
    competitor_1_url = Column(String(500), nullable=False)
    competitor_2_name = Column(String(255), nullable=False)
    competitor_2_url = Column(String(500), nullable=False)
    priorities = Column(Text, nullable=True)
    recipient_email = Column(String(255), nullable=False)

    status = Column(String(30), default="QUEUED") 
    # 'QUEUED', 'RESEARCHING', 'ANALYZING', 'COMPLETED', 'FAILED'
    email_status = Column(String(30), default="NOT_SENT")
    # 'NOT_SENT', 'SENDING', 'EMAIL_SENT', 'EMAIL_FAILED'

    error_detail = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    customer = relationship("Customer", back_populates="analyses")
    report = relationship("AnalysisReport", back_populates="analysis", uselist=False, cascade="all, delete-orphan")
    research_sources = relationship("ResearchSource", back_populates="analysis", cascade="all, delete-orphan")

class ResearchSource(Base):
    __tablename__ = "research_sources"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    analysis_id = Column(String(36), ForeignKey("analysis_jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    entity_name = Column(String(255), nullable=False) # e.g. 'Ramco Systems', 'SAP SuccessFactors', 'Workday'
    url = Column(String(500), nullable=False)
    page_type = Column(String(50), nullable=False) # 'homepage', 'pricing', 'features', 'documentation'
    http_status = Column(Integer, default=200)
    scraped_snippet = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    analysis = relationship("AnalysisJob", back_populates="research_sources")

class AnalysisReport(Base):
    __tablename__ = "analysis_reports"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    analysis_id = Column(String(36), ForeignKey("analysis_jobs.id", ondelete="CASCADE"), nullable=False, unique=True)
    customer_id = Column(String(36), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    
    report_json = Column(JSON, nullable=False)
    report_markdown = Column(Text, nullable=False)
    report_html = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    analysis = relationship("AnalysisJob", back_populates="report")

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    customer_id = Column(String(36), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True)
    action = Column(String(100), nullable=False) # 'EMAIL_CONNECTION_CREATED', 'ANALYSIS_SUBMITTED', 'REPORT_VIEWED', 'EMAIL_DISPATCHED', 'CROSS_TENANT_BLOCKED'
    resource_id = Column(String(100), nullable=True)
    details = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    customer = relationship("Customer", back_populates="audit_logs")
