from fastapi import APIRouter, Header, HTTPException, status, Depends
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import get_db
from app.models.domain import AnalysisJob, AnalysisReport, ResearchSource, AuditLog
from app.models.schemas import WorkflowCallbackPayload

router = APIRouter(prefix="/internal/callbacks", tags=["Internal Workflow Callbacks"])

@router.post("/workflow")
def n8n_workflow_callback(
    payload: WorkflowCallbackPayload,
    x_callback_secret: str = Header(None, alias="X-Callback-Secret"),
    db: Session = Depends(get_db)
):
    """Authenticated internal callback endpoint invoked by n8n upon workflow completion or failure."""
    if x_callback_secret != settings.INTERNAL_CALLBACK_SECRET:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized: Invalid internal callback secret."
        )

    job = db.query(AnalysisJob).filter(AnalysisJob.id == payload.analysis_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    if payload.status == "FAILED":
        job.status = "FAILED"
        job.error_detail = payload.error_detail or "Workflow reported an unhandled failure during execution."
        db.add(AuditLog(
            customer_id=job.customer_id,
            action="WORKFLOW_EXECUTION_FAILED",
            resource_id=job.id,
            details={"error": job.error_detail}
        ))
        db.commit()
        return {"status": "ok", "message": "Job marked as FAILED"}

    # Handle completion
    job.status = "COMPLETED"
    job.error_detail = None

    # Correlate and record research source pages if provided
    if payload.research_sources:
        # Clear existing sources for idempotency if rerun
        db.query(ResearchSource).filter(ResearchSource.analysis_id == job.id).delete()
        for src in payload.research_sources:
            db.add(ResearchSource(
                analysis_id=job.id,
                entity_name=src.entity_name,
                url=src.url,
                page_type=src.page_type,
                http_status=src.http_status,
                scraped_snippet=src.scraped_snippet
            ))

    if payload.report_json and payload.report_markdown:
        existing_report = db.query(AnalysisReport).filter(AnalysisReport.analysis_id == job.id).first()
        if existing_report:
            existing_report.report_json = payload.report_json
            existing_report.report_markdown = payload.report_markdown
            existing_report.report_html = payload.report_html or payload.report_markdown
        else:
            new_report = AnalysisReport(
                analysis_id=job.id,
                customer_id=job.customer_id,
                report_json=payload.report_json,
                report_markdown=payload.report_markdown,
                report_html=payload.report_html or payload.report_markdown
            )
            db.add(new_report)

    db.add(AuditLog(
        customer_id=job.customer_id,
        action="ANALYSIS_REPORT_STORED",
        resource_id=job.id,
        details={"report_sections": list(payload.report_json.keys()) if payload.report_json else []}
    ))

    db.commit()
    return {"status": "ok", "message": "Job marked as COMPLETED and report stored"}
