import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "Competitive Analysis Engine"
    API_V1_STR: str = "/api/v1"
    DATABASE_URL: str = "sqlite:///./competitive_analysis.db"
    
    # Cryptography master secret for customer sender credentials
    # 32 url-safe base64-encoded bytes (Fernet key)
    ENCRYPTION_KEY: str = os.getenv(
        "ENCRYPTION_KEY", 
        "U2x2aFlhWWp1M1BvT25Jc3ZNRkJ0dGl4TGxHQTVDdzY="
    )
    
    # Internal callback authorization token between n8n and FastAPI
    INTERNAL_CALLBACK_SECRET: str = os.getenv(
        "INTERNAL_CALLBACK_SECRET", 
        "internal_shared_secret_n8n_fastapi_2026"
    )
    
    # Reusable n8n webhook endpoint
    N8N_WEBHOOK_URL: str = os.getenv(
        "N8N_WEBHOOK_URL", 
        "http://localhost:5678/webhook/competitive-analysis"
    )

    # Google OAuth 2.0 Client credentials
    GOOGLE_CLIENT_ID: str = os.getenv("GOOGLE_CLIENT_ID", "")
    GOOGLE_CLIENT_SECRET: str = os.getenv("GOOGLE_CLIENT_SECRET", "")
    GOOGLE_REDIRECT_URI: str = os.getenv(
        "GOOGLE_REDIRECT_URI", 
        "http://localhost:8000/api/v1/connections/oauth/google/callback"
    )

    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
