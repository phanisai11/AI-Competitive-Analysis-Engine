from fastapi import Security, HTTPException, status, Depends
from fastapi.security import APIKeyHeader
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.domain import Customer

API_KEY_HEADER = APIKeyHeader(name="X-API-Key", auto_error=False)

def get_current_customer(
    api_key: str = Security(API_KEY_HEADER),
    db: Session = Depends(get_db)
) -> Customer:
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-API-Key header. Provide your customer API key."
        )
    customer = db.query(Customer).filter(Customer.api_key == api_key).first()
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API Key. Customer account not found."
        )
    return customer
