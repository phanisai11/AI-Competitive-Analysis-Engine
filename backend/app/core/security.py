import base64
from cryptography.fernet import Fernet
from app.core.config import settings

def _get_fernet() -> Fernet:
    key = settings.ENCRYPTION_KEY
    if len(key) != 44 or not key.endswith("="):
        # normalize or generate valid 32-byte urlsafe key
        padded = base64.urlsafe_b64encode(key.ljust(32)[:32].encode())
        return Fernet(padded)
    return Fernet(key.encode())

def encrypt_secret(plain_text: str) -> str:
    """Encrypt a secret credential (e.g. SMTP password or OAuth token)."""
    f = _get_fernet()
    return f.encrypt(plain_text.encode("utf-8")).decode("utf-8")

def decrypt_secret(cipher_text: str) -> str:
    """Decrypt an encrypted credential."""
    f = _get_fernet()
    return f.decrypt(cipher_text.encode("utf-8")).decode("utf-8")
