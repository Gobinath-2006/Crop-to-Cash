from datetime import timedelta, timezone
import hmac
from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.api.rate_limit import limiter
from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import AppError, bad_request, forbidden
from app.integrations.otp import generate_otp_code, get_otp_provider
from app.models.entities import OTPChallenge, RefreshToken, User, UserProfile
from app.schemas.auth import (
    AdminBootstrapIn,
    DemoLoginIn,
    RefreshTokenIn,
    RequestOTPIn,
    RequestOTPOut,
    TokenPairOut,
    UserWithProfileOut,
    VerifyOTPIn,
)
from app.schemas.common import MessageResponse
from app.security.auth import (
    create_access_token,
    create_refresh_token_raw,
    get_current_user,
    hash_token,
    utc_now,
)
from app.services.audit import record_audit


router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()


def _as_utc(dt):
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _issue_token_pair(db: Session, user: User, is_new_user: bool = False) -> TokenPairOut:
    access_token = create_access_token(user.id, user.role)
    raw_refresh = create_refresh_token_raw()
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_token(raw_refresh),
            expires_at=utc_now() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        )
    )
    db.commit()
    db.refresh(user)
    return TokenPairOut(
        access_token=access_token,
        refresh_token=raw_refresh,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserWithProfileOut.model_validate(user),
        is_new_user=is_new_user,
    )


@router.post("/request-otp", response_model=RequestOTPOut)
@limiter.limit("5/minute")
def request_otp(request: Request, payload: RequestOTPIn, db: Session = Depends(get_db)):
    phone = payload.phone.strip()
    code = generate_otp_code()

    # Invalidate older unconsumed OTPs for this phone
    db.query(OTPChallenge).filter(
        OTPChallenge.phone == phone,
        OTPChallenge.is_consumed.is_(False),
    ).update({"is_consumed": True})

    challenge = OTPChallenge(
        phone=phone,
        code_hash=hash_token(f"{phone}:{code}"),
        expires_at=utc_now() + timedelta(seconds=settings.OTP_EXPIRY_SECONDS),
    )
    db.add(challenge)
    db.commit()

    provider = get_otp_provider()
    delivery = provider.send_otp(phone, code)
    if not delivery.delivered:
        raise AppError(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "OTP_DELIVERY_FAILED",
            delivery.message or "Failed to dispatch OTP",
            "OTP அனுப்புவதில் சிக்கல் ஏற்பட்டது",
        )

    return RequestOTPOut(
        phone=phone,
        provider=delivery.provider,
        expires_in_seconds=settings.OTP_EXPIRY_SECONDS,
        is_demo_fallback=delivery.is_demo_fallback,
        dev_otp_preview=delivery.dev_otp_preview if settings.is_development else None,
        message=delivery.message,
    )


@router.post("/verify-otp", response_model=TokenPairOut)
@limiter.limit("10/minute")
def verify_otp(request: Request, payload: VerifyOTPIn, db: Session = Depends(get_db)):
    phone = payload.phone.strip()
    challenge = (
        db.query(OTPChallenge)
        .filter(OTPChallenge.phone == phone, OTPChallenge.is_consumed.is_(False))
        .order_by(OTPChallenge.created_at.desc())
        .first()
    )
    if not challenge:
        raise bad_request("No active OTP request found for this phone.", "செல்லுபடியாகும் OTP இல்லை.")

    now = utc_now()
    if _as_utc(challenge.expires_at) < now:
        challenge.is_consumed = True
        db.commit()
        raise bad_request("OTP has expired. Please request a new one.", "OTP காலாவதியாகிவிட்டது.")

    if challenge.attempts >= settings.OTP_MAX_ATTEMPTS:
        challenge.is_consumed = True
        db.commit()
        raise AppError(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "OTP_MAX_ATTEMPTS",
            "Too many failed OTP attempts. Request a new OTP.",
            "அதிகமான தவறான முயற்சிகள். புதிய OTP கோரவும்.",
        )

    expected_hash = hash_token(f"{phone}:{payload.code.strip()}")
    if not hmac.compare_digest(challenge.code_hash, expected_hash):
        challenge.attempts += 1
        db.commit()
        raise bad_request("Invalid OTP code.", "தவறான OTP எண்.")

    challenge.is_consumed = True

    user = db.query(User).filter(User.phone == phone, User.is_deleted.is_(False)).first()
    is_new_user = False
    if not user:
        is_new_user = True
        chosen_role = payload.role or "customer"
        user = User(phone=phone, role=chosen_role, is_active=True, is_verified=False, is_demo=False)
        db.add(user)
        db.flush()
        db.add(
            UserProfile(
                user_id=user.id,
                full_name="",
                state="Tamil Nadu",
                verification_status="unsubmitted",
                preferred_language="ta",
            )
        )
        record_audit(db, user.id, "USER_REGISTERED", "user", str(user.id), {"role": chosen_role})
    else:
        record_audit(db, user.id, "USER_LOGIN_OTP", "user", str(user.id))

    return _issue_token_pair(db, user, is_new_user=is_new_user)


@router.post("/demo-login", response_model=TokenPairOut)
def demo_login(payload: DemoLoginIn, db: Session = Depends(get_db)):
    """Development-only quick login for clearly labelled seeded demo accounts."""
    if not settings.is_development:
        raise forbidden("Demo login is disabled outside development mode.")

    user = (
        db.query(User)
        .filter(User.phone == payload.phone.strip(), User.is_demo.is_(True), User.is_deleted.is_(False))
        .first()
    )
    if not user:
        raise bad_request("Seeded demo account not found for this phone.", "டெமோ கணக்கு கிடைக்கவில்லை.")

    record_audit(db, user.id, "DEMO_LOGIN", "user", str(user.id), {"role": user.role})
    return _issue_token_pair(db, user, is_new_user=False)


@router.get("/demo-accounts")
def list_demo_accounts(db: Session = Depends(get_db)):
    """Lists clearly labelled sample accounts in development mode only."""
    if not settings.is_development:
        return {"accounts": [], "note": "Disabled in production"}

    users = db.query(User).filter(User.is_demo.is_(True), User.is_deleted.is_(False)).all()
    items = []
    for u in users:
        items.append(
            {
                "phone": u.phone,
                "role": u.role,
                "name": u.profile.full_name if u.profile else "",
                "business_name": u.profile.business_name if u.profile else None,
                "district": u.profile.district if u.profile else None,
                "is_verified": u.is_verified,
                "label": "DEMO_SAMPLE_ACCOUNT",
            }
        )
    return {"accounts": items}


@router.post("/refresh", response_model=TokenPairOut)
def refresh_tokens(payload: RefreshTokenIn, db: Session = Depends(get_db)):
    token_row = (
        db.query(RefreshToken)
        .filter(RefreshToken.token_hash == hash_token(payload.refresh_token))
        .first()
    )
    if not token_row or token_row.revoked:
        raise AppError(status.HTTP_401_UNAUTHORIZED, "INVALID_REFRESH", "Invalid or revoked refresh token")
    if _as_utc(token_row.expires_at) < utc_now():
        raise AppError(status.HTTP_401_UNAUTHORIZED, "EXPIRED_REFRESH", "Refresh token expired")

    user = db.query(User).filter(User.id == token_row.user_id, User.is_deleted.is_(False)).first()
    if not user or not user.is_active:
        raise AppError(status.HTTP_401_UNAUTHORIZED, "USER_INACTIVE", "User inactive")

    # Rotate refresh token
    token_row.revoked = True
    return _issue_token_pair(db, user, is_new_user=False)


@router.post("/logout", response_model=MessageResponse)
def logout(
    payload: RefreshTokenIn | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload and payload.refresh_token:
        db.query(RefreshToken).filter(
            RefreshToken.user_id == current_user.id,
            RefreshToken.token_hash == hash_token(payload.refresh_token),
        ).update({"revoked": True})
    else:
        db.query(RefreshToken).filter(RefreshToken.user_id == current_user.id).update({"revoked": True})
    db.commit()
    return MessageResponse(message="Logged out successfully", message_ta="வெற்றிகரமாக வெளியேறினீர்கள்")


@router.post("/bootstrap-admin", response_model=TokenPairOut)
def bootstrap_admin(payload: AdminBootstrapIn, db: Session = Depends(get_db)):
    """Securely provision an admin using server-side BOOTSTRAP_ADMIN_SECRET."""
    if not settings.BOOTSTRAP_ADMIN_SECRET or not hmac.compare_digest(
        payload.bootstrap_secret, settings.BOOTSTRAP_ADMIN_SECRET
    ):
        raise forbidden("Invalid admin bootstrap credentials.")

    user = db.query(User).filter(User.phone == payload.phone.strip()).first()
    if not user:
        user = User(phone=payload.phone.strip(), role="admin", is_active=True, is_verified=True)
        db.add(user)
        db.flush()
        db.add(
            UserProfile(
                user_id=user.id,
                full_name=payload.full_name,
                state="Tamil Nadu",
                verification_status="verified",
                preferred_language="en",
            )
        )
    else:
        user.role = "admin"
        user.is_verified = True
    record_audit(db, user.id, "ADMIN_BOOTSTRAPPED", "user", str(user.id))
    return _issue_token_pair(db, user, is_new_user=False)
