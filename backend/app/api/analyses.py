from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from app.api.deps import get_current_customer
from app.core.database import get_db
from app.models.domain import Customer, AnalysisJob, EmailConnection, AuditLog
from app.models.schemas import (
    AnalysisRequestCreate, 
    AnalysisJobResponse, 
    AnalysisDetailResponse
)
from app.services.workflow import trigger_n8n_workflow
from app.services.mailer import send_customer_report_email

router = APIRouter(prefix="/analyses", tags=["Competitive Analyses"])

@router.post("", response_model=AnalysisJobResponse, status_code=status.HTTP_201_CREATED)
async def create_analysis_request(
    payload: AnalysisRequestCreate,
    background_tasks: BackgroundTasks,
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db)
):
    """Submits a competitive analysis request and triggers the reusable n8n workflow."""
    # Verify customer has a connected sender mailbox
    conn = db.query(EmailConnection).filter(EmailConnection.customer_id == customer.id).first()
    if not conn:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Customer has not connected a sender email account. Please connect one via POST /api/v1/connections/email first."
        )

    job = AnalysisJob(
        customer_id=customer.id,
        target_company=payload.target_company,
        target_url=payload.target_url,
        competitor_1_name=payload.competitor_1_name,
        competitor_1_url=payload.competitor_1_url,
        competitor_2_name=payload.competitor_2_name,
        competitor_2_url=payload.competitor_2_url,
        priorities=payload.priorities,
        recipient_email=payload.recipient_email,
        status="QUEUED"
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    db.add(AuditLog(
        customer_id=customer.id,
        action="ANALYSIS_JOB_CREATED",
        resource_id=job.id,
        details={"target": payload.target_company, "recipient": payload.recipient_email}
    ))

    # Trigger n8n workflow asynchronously in background
    background_tasks.add_task(trigger_n8n_workflow, job)
    
    # Update state to RUNNING/RESEARCHING
    job.status = "RESEARCHING"
    db.commit()
    db.refresh(job)
    return job

@router.get("/{analysis_id}", response_model=AnalysisDetailResponse)
def get_analysis_status_and_report(
    analysis_id: str,
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db)
):
    """Retrieves analysis job status, sources, and generated report. Enforces strict multi-tenant isolation."""
    job = db.query(AnalysisJob).filter(AnalysisJob.id == analysis_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis job not found.")

    # Strict multi-tenant security guard: Customer A cannot view Customer B's report
    if job.customer_id != customer.id:
        db.add(AuditLog(
            customer_id=customer.id,
            action="CROSS_TENANT_ACCESS_BLOCKED",
            resource_id=analysis_id,
            details={"attempted_job_owner": job.customer_id}
        ))
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Access Denied: You do not have permission to view another customer's analysis report."
        )

    db.add(AuditLog(
        customer_id=customer.id,
        action="REPORT_VIEWED",
        resource_id=job.id,
        details={"status": job.status}
    ))
    db.commit()

    return job

@router.post("/{analysis_id}/send-email", response_model=AnalysisJobResponse)
async def send_report_email(
    analysis_id: str,
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db)
):
    """Sends the report from the customer's own connected mailbox to the report recipient."""
    job = db.query(AnalysisJob).filter(AnalysisJob.id == analysis_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis job not found.")

    # Multi-tenant cross-account sender spoofing protection
    if job.customer_id != customer.id:
        db.add(AuditLog(
            customer_id=customer.id,
            action="CROSS_TENANT_EMAIL_SPOOF_BLOCKED",
            resource_id=analysis_id,
            details={"attempted_job_owner": job.customer_id}
        ))
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Access Denied: Cannot trigger email delivery for another customer's job."
        )

    if job.status != "COMPLETED" or not job.report:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot send email: Analysis status is '{job.status}'. Report must be COMPLETED."
        )

    conn = db.query(EmailConnection).filter(EmailConnection.customer_id == customer.id).first()
    if not conn:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No connected sender email account found for this customer."
        )

    subject = f"Competitive Intelligence Report: {job.target_company} vs {job.competitor_1_name} & {job.competitor_2_name}"
    
    job.email_status = "SENDING"
    db.commit()

    try:
        await send_customer_report_email(
            connection=conn,
            recipient_email=job.recipient_email,
            subject=subject,
            markdown_content=job.report.report_markdown,
            html_content=job.report.report_html
        )
        job.email_status = "EMAIL_SENT"
        job.error_detail = None
        db.add(AuditLog(
            customer_id=customer.id,
            action="EMAIL_DISPATCHED_SUCCESS",
            resource_id=job.id,
            details={"from": conn.sender_email, "to": job.recipient_email}
        ))
    except Exception as e:
        # Keep analysis status as COMPLETED, but clearly record email failure
        job.email_status = "EMAIL_FAILED"
        job.error_detail = f"Email delivery failed: {str(e)}"
        db.add(AuditLog(
            customer_id=customer.id,
            action="EMAIL_DISPATCHED_FAILED",
            resource_id=job.id,
            details={"from": conn.sender_email, "to": job.recipient_email, "error": str(e)}
        ))

    db.commit()
    db.refresh(job)
    return job
