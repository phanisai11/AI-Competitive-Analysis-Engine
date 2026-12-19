import logging
from email.message import EmailMessage
import aiosmtplib
from app.core.security import decrypt_secret
from app.models.domain import EmailConnection

logger = logging.getLogger(__name__)

async def send_customer_report_email(
    connection: EmailConnection,
    recipient_email: str,
    subject: str,
    markdown_content: str,
    html_content: str
) -> bool:
    """Sends an email using the specific customer's connected sender mailbox."""
    sender_email = connection.sender_email
    plain_secret = decrypt_secret(connection.encrypted_credentials)

    msg = EmailMessage()
    msg["From"] = sender_email
    msg["To"] = recipient_email
    msg["Subject"] = subject
    msg.set_content(markdown_content)
    msg.add_alternative(html_content, subtype="html")

    try:
        host = connection.smtp_host or "smtp.gmail.com"
        port = int(connection.smtp_port or 587)
        logger.info(f"Connecting to SMTP {host}:{port} as sender {sender_email}")
        
        await aiosmtplib.send(
            msg,
            hostname=host,
            port=port,
            username=sender_email,
            password=plain_secret,
            start_tls=True,
            timeout=15.0
        )
        logger.info(f"Email sent successfully from {sender_email} to {recipient_email}")
        return True
    except Exception as e:
        logger.error(f"Failed to send email from {sender_email} to {recipient_email}: {e}")
        raise e
