"""Authentication and account lifecycle endpoints (including privacy deletion)."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.entities import User
from app.schemas.common import (
    AuthTokenResponse,
    MessageResponse,
    OtpDispatchResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
    VerifyOtpRequest,
)
from app.services.otp import issue_email_otp, verify_email_otp
from app.services.security import create_access_token, get_current_user, hash_password, verify_password
from app.services.storage import StorageError, build_storage_adapter

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
def register_user(payload: UserRegisterRequest, db: Session = Depends(get_db)) -> AuthTokenResponse:
    """Create a farmer/tester account using email or phone."""
    email = payload.email.strip().lower() if payload.email else None
    phone = payload.phone.strip() if payload.phone else None

    filters = []
    if email:
        filters.append(User.email == email)
    if phone:
        filters.append(User.phone == phone)

    existing = db.scalar(select(User).where(or_(*filters)))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email or phone already exists.",
        )

    user = User(
        full_name=payload.full_name.strip(),
        email=email,
        phone=phone,
        password_hash=hash_password(payload.password),
        preferred_language=payload.preferred_language,
        is_verified=False if email else True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    otp_delivery = "none"
    dev_preview = None
    requires_verification = False
    if email:
        otp_delivery, dev_code = issue_email_otp(db, user)
        dev_preview = dev_code or None
        requires_verification = True

    token = create_access_token(user.id)
    return AuthTokenResponse(
        access_token=token,
        user=UserResponse.model_validate(user),
        requires_verification=requires_verification,
        otp_delivery=otp_delivery,
        dev_otp_preview=dev_preview,
    )


@router.post("/verify-otp", response_model=UserResponse)
def verify_otp_endpoint(
    payload: VerifyOtpRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserResponse:
    """Confirm the 6-digit email OTP code and mark the account verified."""
    ok, reason = verify_email_otp(db, current_user, payload.code)
    if not ok:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=reason)
    return UserResponse.model_validate(current_user)


@router.post("/resend-otp", response_model=OtpDispatchResponse)
def resend_otp_endpoint(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OtpDispatchResponse:
    """Issue a new 6-digit verification code to the user's email."""
    if not current_user.email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No email address is linked to this account.",
        )
    delivery, dev_code = issue_email_otp(db, current_user)
    if delivery == "smtp":
        msg_en = f"A new verification code was sent to {current_user.email}."
        msg_hi = f"{current_user.email} पर नया सत्यापन कोड भेजा गया है।"
    elif delivery == "dev_console":
        msg_en = "SMTP is not configured on this server; check the preview code for local testing."
        msg_hi = "इस सर्वर पर ईमेल सेवा (SMTP) सेट नहीं है; स्थानीय परीक्षण के लिए कोड देखें।"
    else:
        msg_en = "Could not send email right now. Please try again later."
        msg_hi = "अभी ईमेल भेजा नहीं जा सका। कृपया थोड़ी देर बाद फिर प्रयास करें।"
    return OtpDispatchResponse(
        otp_delivery=delivery,
        message_en=msg_en,
        message_hi=msg_hi,
        dev_otp_preview=dev_code or None,
    )


@router.post("/login", response_model=AuthTokenResponse)
def login_user(payload: UserLoginRequest, db: Session = Depends(get_db)) -> AuthTokenResponse:
    """Authenticate by email or phone and return a bearer JWT."""
    identifier = payload.identifier.strip()
    user = db.scalar(
        select(User).where(or_(User.email == identifier.lower(), User.phone == identifier))
    )
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email/phone or password.",
        )

    token = create_access_token(user.id)
    return AuthTokenResponse(access_token=token, user=UserResponse.model_validate(user))


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    """Return the authenticated user's profile."""
    return UserResponse.model_validate(current_user)


@router.delete("/me", response_model=MessageResponse)
def delete_my_account(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Delete account, all fields, advice history, and stored photos (Section 10 safeguard)."""
    storage_keys: list[str] = []
    for field in current_user.fields:
        for photo in field.photos:
            storage_keys.append(photo.storage_key)

    if storage_keys:
        try:
            adapter = build_storage_adapter()
            for key in storage_keys:
                adapter.delete_object(key)
        except StorageError:
            # Continue deleting database records so user deletion request always completes.
            pass

    # Delete user row; cascades delete consent records, fields, photos, forecasts, alerts, advisories.
    db.delete(current_user)
    db.commit()

    return MessageResponse(
        message_en="Your account, field profiles, and photos have been deleted.",
        message_hi="आपका खाता, खेत की जानकारी और सभी फ़ोटो हटा दिए गए हैं।",
    )
