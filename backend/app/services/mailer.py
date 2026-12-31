from email.message import EmailMessage
import logging
import smtplib

from app.core.config import get_settings

logger = logging.getLogger("ocean_hazard.mailer")


def send_password_reset_email(to_email: str, reset_link: str) -> None:
    """Send reset links via SMTP; expose them in console only during development."""
    settings = get_settings()
    if not settings.SMTP_HOST:
        if settings.ENVIRONMENT.lower() == "production":
            logger.error("Password reset email not sent because SMTP is not configured.")
        else:
            logger.warning("[DEV MAILER] Reset link for %s: %s", to_email, reset_link)
            print(f"[DEV MAILER] Password reset link for {to_email}: {reset_link}")
        return

    msg = EmailMessage()
    msg["Subject"] = "Reset your Ocean Hazard Analytics password"
    msg["From"] = settings.MAIL_FROM
    msg["To"] = to_email
    msg.set_content(
        f"We received a request to reset your Ocean Hazard Analytics password.\n\n"
        f"Reset link (valid for 30 minutes):\n{reset_link}\n"
    )
    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            server.starttls()
            if settings.SMTP_USER and settings.SMTP_PASSWORD:
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
    except Exception as exc:
        logger.error("SMTP send failed: %s", exc)
        if settings.ENVIRONMENT.lower() != "production":
            print(f"[DEV MAILER FALLBACK] Password reset link for {to_email}: {reset_link}")
