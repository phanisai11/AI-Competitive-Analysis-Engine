from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.api.deps import get_current_customer
from app.core.database import get_db
from app.core.security import encrypt_secret
from app.models.domain import Customer, EmailConnection
from app.models.schemas import EmailConnectionCreate, EmailConnectionResponse

router = APIRouter(prefix="/connections", tags=["Email Connections"])

@router.post("/email", response_model=EmailConnectionResponse, status_code=status.HTTP_201_CREATED)
def register_email_connection(
    payload: EmailConnectionCreate,
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db)
):
    """Associates and securely encrypts a customer's personal sender mailbox."""
    existing = db.query(EmailConnection).filter(EmailConnection.customer_id == customer.id).first()
    
    encrypted_creds = encrypt_secret(payload.app_password_or_token)

    if existing:
        existing.provider = payload.provider
        existing.sender_email = payload.sender_email
        existing.encrypted_credentials = encrypted_creds
        existing.smtp_host = payload.smtp_host
        existing.smtp_port = payload.smtp_port
        existing.status = "ACTIVE"
        db.commit()
        db.refresh(existing)
        return existing

    new_conn = EmailConnection(
        customer_id=customer.id,
        provider=payload.provider,
        sender_email=payload.sender_email,
        encrypted_credentials=encrypted_creds,
        smtp_host=payload.smtp_host,
        smtp_port=payload.smtp_port,
        status="ACTIVE"
    )
    db.add(new_conn)
    db.commit()
    db.refresh(new_conn)
    return new_conn

@router.get("/email", response_model=EmailConnectionResponse)
def get_email_connection(
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db)
):
    """Inspects the customer's active connected email account (secrets remain encrypted)."""
    conn = db.query(EmailConnection).filter(EmailConnection.customer_id == customer.id).first()
    if not conn:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No email account connected for this customer. Connect one via POST /api/v1/connections/email"
        )
    return conn

@router.get("/oauth/google/authorize")
def get_google_oauth_authorize_url(
    customer: Customer = Depends(get_current_customer)
):
    """Generates the Google OAuth 2.0 consent screen URL for the authenticated customer."""
    from app.core.config import settings
    import urllib.parse

    if not settings.GOOGLE_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="GOOGLE_CLIENT_ID not configured in environment. Provide credentials or use direct token/app password."
        )

    scopes = [
        "https://www.googleapis.com/auth/gmail.send",
        "https://www.googleapis.com/auth/userinfo.email"
    ]
    params = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": " ".join(scopes),
        "access_type": "offline",
        "prompt": "consent",
        "state": customer.id
    }
    url = f"https://accounts.google.com/o/oauth2/v2/auth?{urllib.parse.urlencode(params)}"
    return {"authorize_url": url, "state": customer.id}
