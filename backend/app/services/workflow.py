import logging
import httpx
from app.core.config import settings
from app.models.domain import AnalysisJob

logger = logging.getLogger(__name__)

async def trigger_n8n_workflow(job: AnalysisJob) -> bool:
    """Dispatches the competitive analysis job payload to the reusable n8n webhook."""
    payload = {
        "analysis_id": job.id,
        "customer_id": job.customer_id,
        "target_company": job.target_company,
        "target_url": job.target_url,
        "competitor_1_name": job.competitor_1_name,
        "competitor_1_url": job.competitor_1_url,
        "competitor_2_name": job.competitor_2_name,
        "competitor_2_url": job.competitor_2_url,
        "priorities": job.priorities,
        "recipient_email": job.recipient_email,
        "callback_url": f"http://localhost:8000{settings.API_V1_STR}/internal/callbacks/workflow",
        "callback_secret": settings.INTERNAL_CALLBACK_SECRET,
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            logger.info(f"Triggering n8n webhook at {settings.N8N_WEBHOOK_URL} for job {job.id}")
            resp = await client.post(settings.N8N_WEBHOOK_URL, json=payload)
            if resp.status_code in [200, 201, 202]:
                logger.info(f"n8n webhook triggered successfully for job {job.id}")
                return True
            else:
                logger.warning(f"n8n returned non-200 status {resp.status_code}: {resp.text}")
                return False
    except Exception as e:
        logger.error(f"Error calling n8n webhook for job {job.id}: {e}")
        # In local PoC mode without live n8n running, we log gracefully
        return False
