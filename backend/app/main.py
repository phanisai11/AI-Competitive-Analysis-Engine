import logging
from fastapi import FastAPI
from app.core.config import settings
from app.core.database import Base, engine, SessionLocal
from app.models.domain import Customer
from app.api.connections import router as connections_router
from app.api.analyses import router as analyses_router
from app.api.callbacks import router as callbacks_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Auto-create tables for local PoC
Base.metadata.create_all(bind=engine)

def seed_sample_customers():
    """Seeds Customer A (Alpha) and Customer B (Beta) if absent."""
    db = SessionLocal()
    try:
        cust_a = db.query(Customer).filter(Customer.api_key == "key_cust_alpha").first()
        if not cust_a:
            cust_a = Customer(
                id="cust_alpha_001",
                name="Customer Alpha Corp",
                api_key="key_cust_alpha"
            )
            db.add(cust_a)
            logger.info("Seeded Customer A: id=cust_alpha_001, api_key=key_cust_alpha")

        cust_b = db.query(Customer).filter(Customer.api_key == "key_cust_beta").first()
        if not cust_b:
            cust_b = Customer(
                id="cust_beta_002",
                name="Customer Beta Ltd",
                api_key="key_cust_beta"
            )
            db.add(cust_b)
            logger.info("Seeded Customer B: id=cust_beta_002, api_key=key_cust_beta")

        db.commit()
    finally:
        db.close()

seed_sample_customers()

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Backend AI Developer Practical Assignment — AI Competitive Analysis with Reusable n8n Integration & Tenant Email Isolation",
    version="1.0.0"
)

app.include_router(connections_router, prefix=settings.API_V1_STR)
app.include_router(analyses_router, prefix=settings.API_V1_STR)
app.include_router(callbacks_router, prefix=settings.API_V1_STR)

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "database": "connected"
    }
