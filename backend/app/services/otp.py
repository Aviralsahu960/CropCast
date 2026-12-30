"""Email OTP generation, hashing, verification, and optional SMTP delivery."""

import hashlib
import hmac
import logging
import secrets
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.entities import EmailOtp, User

logger = logging.getLogger("cropcast.otp")
MAX_OTP_ATTEMPTS = 5


def _hash_code(code: str, user_id: str) -> str:
    settings = get_settings()
    key = settings.jwt_secret_key.encode("utf-8")
    msg = f"{user_id}:{code}".encode("utf-8")
    return hmac.new(key, msg, hashlib.sha256).hexdigest()


def _send_otp_email(to_email: str, code: str, lang: str = "en") -> str:
    """Send verification code via SMTP if configured; otherwise log honestly for dev."""
    settings = get_settings()
    if not (settings.smtp_host and settings.smtp_user and settings.smtp_password):
        logger.warning("[CropCast DEV OTP] %s -> %s (SMTP not configured)", to_email, code)
        print(f"[CropCast DEV OTP] Email={to_email} Code={code}")
        return "dev_console"

    sender = settings.smtp_from or settings.smtp_user
    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = to_email
    if lang == "hi":
        msg["Subject"] = f"CropCast सत्यापन कोड: {code}"
        msg.set_content(
            f"नमस्ते,\n\nआपका CropCast खाता सत्यापन कोड है: {code}\n"
            f"यह कोड {settings.otp_expire_minutes} मिनट तक मान्य है।\n\n"
            f"यदि आपने यह अनुरोध नहीं किया है, तो इस ईमेल को अनदेखा करें।"
        )
    else:
        msg["Subject"] = f"Your CropCast verification code: {code}"
        msg.set_content(
            f"Hello,\n\nYour CropCast verification code is: {code}\n"
            f"This code expires in {settings.otp_expire_minutes} minutes.\n\n"
            f"If you did not request this, you can safely ignore this email."
        )

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as server:
            server.starttls()
            server.login(settings.smtp_user, settings.smtp_password)
            server.send_message(msg)
        return "smtp"
    except Exception as exc:
        logger.error("Failed to send OTP email to %s: %s", to_email, exc)
        return "failed"


def issue_email_otp(db: Session, user: User) -> tuple[str, str]:
    """Create a fresh 6-digit OTP for `user.email` and attempt delivery.

    Returns (delivery_mode, dev_preview_code_or_empty).
    `dev_preview_code` is populated ONLY when `APP_ENV=development` and SMTP is unconfigured.
    """
    settings = get_settings()
    if not user.email:
        return "none", ""

    # Invalidate older unused codes for this user.
    older = db.scalars(
        select(EmailOtp).where(EmailOtp.user_id == user.id, EmailOtp.used.is_(False))
    ).all()
    for row in older:
        row.used = True

    code = f"{secrets.randbelow(900000) + 100000:06d}"
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.otp_expire_minutes)
    otp_row = EmailOtp(
        user_id=user.id,
        email=user.email,
        code_hash=_hash_code(code, user.id),
        expires_at=expires_at,
    )
    db.add(otp_row)
    db.commit()

    delivery_mode = _send_otp_email(user.email, code, lang=user.preferred_language)
    dev_code = code if (delivery_mode == "dev_console" and settings.app_env == "development") else ""
    return delivery_mode, dev_code


def verify_email_otp(db: Session, user: User, submitted_code: str) -> tuple[bool, str]:
    """Validate submitted 6-digit OTP against the latest active record."""
    otp = db.scalar(
        select(EmailOtp)
        .where(EmailOtp.user_id == user.id, EmailOtp.used.is_(False))
        .order_by(desc(EmailOtp.created_at))
        .limit(1)
    )
    if otp is None:
        return False, "No active verification code found. Please request a new code."

    now = datetime.now(timezone.utc)
    expires_at = otp.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < now:
        otp.used = True
        db.commit()
        return False, "This code has expired. Please request a new code."

    if otp.attempts >= MAX_OTP_ATTEMPTS:
        otp.used = True
        db.commit()
        return False, "Too many wrong attempts. Please request a new code."

    expected = otp.code_hash
    actual = _hash_code(submitted_code.strip(), user.id)
    if not hmac.compare_digest(expected, actual):
        otp.attempts += 1
        db.commit()
        return False, "Incorrect verification code. Please try again."

    otp.used = True
    user.is_verified = True
    db.commit()
    db.refresh(user)
    return True, "verified"
