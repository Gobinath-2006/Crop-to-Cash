import uuid
from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import bad_request, forbidden, not_found
from app.integrations.notifications import create_notification
from app.integrations.storage import ALLOWED_DOC_MIME_TYPES, StorageService
from app.models.entities import User, UserProfile, VerificationDocument
from app.schemas.auth import (
    ProfileUpdateIn,
    RoleSelectIn,
    UserWithProfileOut,
    VerificationDocOut,
    VerificationReviewIn,
)
from app.security.auth import get_current_user, require_roles, utc_now
from app.services.audit import record_audit


users_router = APIRouter(prefix="/users", tags=["Users"])
profiles_router = APIRouter(prefix="/profiles", tags=["Profiles"])
verifications_router = APIRouter(prefix="/verifications", tags=["Verifications"])


@users_router.get("/me", response_model=UserWithProfileOut)
def get_me(current_user: User = Depends(get_current_user)):
    return UserWithProfileOut.model_validate(current_user)


@users_router.post("/me/role", response_model=UserWithProfileOut)
def select_role(
    payload: RoleSelectIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Public users can never elevate to admin
    if current_user.role == "admin":
        raise forbidden("Admin role cannot be changed via self-service.")
    current_user.role = payload.role
    record_audit(db, current_user.id, "ROLE_SELECTED", "user", str(current_user.id), {"role": payload.role})
    db.commit()
    db.refresh(current_user)
    return UserWithProfileOut.model_validate(current_user)


@profiles_router.get("/me", response_model=UserWithProfileOut)
def get_my_profile(current_user: User = Depends(get_current_user)):
    return UserWithProfileOut.model_validate(current_user)


@profiles_router.put("/me", response_model=UserWithProfileOut)
def update_my_profile(
    payload: ProfileUpdateIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    if not profile:
        profile = UserProfile(user_id=current_user.id)
        db.add(profile)

    data = payload.model_dump(exclude_unset=True, exclude={"submit_for_verification"})
    for field, value in data.items():
        setattr(profile, field, value)

    if payload.submit_for_verification:
        if not profile.full_name.strip():
            raise bad_request("Full name is required before submitting verification.", "முழுப் பெயர் தேவை.")
        profile.verification_status = "pending"
        profile.rejection_reason = None

    record_audit(db, current_user.id, "PROFILE_UPDATED", "user_profile", str(profile.id))
    db.commit()
    db.refresh(current_user)
    return UserWithProfileOut.model_validate(current_user)


@verifications_router.post("/documents", response_model=VerificationDocOut)
async def upload_verification_document(
    document_type: str = Form(...),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    content_type = file.content_type or "application/octet-stream"
    if content_type not in ALLOWED_DOC_MIME_TYPES:
        raise bad_request("Unsupported document format. Use JPEG, PNG, WebP, or PDF.")

    raw = await file.read()
    storage = StorageService()
    if len(raw) > storage.settings.MAX_UPLOAD_BYTES:
        raise bad_request("Document exceeds 5MB limit.")

    ext = "pdf" if content_type == "application/pdf" else "jpg"
    key = f"verifications/{current_user.id}/{uuid.uuid4()}.{ext}"
    if ext == "jpg":
        storage_url, _ = storage.save_image_with_thumbnail(f"verifications/{current_user.id}", raw, content_type)
    else:
        storage_url = storage.upload_bytes(key, raw, content_type)

    doc = VerificationDocument(
        user_id=current_user.id,
        document_type=document_type.strip(),
        storage_key=storage_url,
        status="pending",
    )
    db.add(doc)

    if current_user.profile and current_user.profile.verification_status == "unsubmitted":
        current_user.profile.verification_status = "pending"

    record_audit(db, current_user.id, "VERIFICATION_DOC_UPLOADED", "verification_document", str(doc.id))
    db.commit()
    db.refresh(doc)
    return VerificationDocOut.model_validate(doc)


@verifications_router.get("/my", response_model=list[VerificationDocOut])
def my_verification_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    docs = (
        db.query(VerificationDocument)
        .filter(VerificationDocument.user_id == current_user.id)
        .order_by(VerificationDocument.created_at.desc())
        .all()
    )
    return [VerificationDocOut.model_validate(d) for d in docs]


@verifications_router.get("/pending", response_model=list[UserWithProfileOut])
def list_pending_verifications(
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    users = (
        db.query(User)
        .join(UserProfile, UserProfile.user_id == User.id)
        .filter(UserProfile.verification_status == "pending", User.is_deleted.is_(False))
        .all()
    )
    return [UserWithProfileOut.model_validate(u) for u in users]


@verifications_router.post("/{user_id}/review", response_model=UserWithProfileOut)
def review_user_verification(
    user_id: uuid.UUID,
    payload: VerificationReviewIn,
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    target = db.query(User).filter(User.id == user_id, User.is_deleted.is_(False)).first()
    if not target or not target.profile:
        raise not_found("User")

    target.profile.verification_status = payload.decision
    if payload.decision == "verified":
        target.is_verified = True
        target.profile.rejection_reason = None
        doc_status = "approved"
        create_notification(
            db,
            target.id,
            "Account Verified",
            "Your Crop to Cash account has been verified by an administrator.",
            "verification",
        )
    else:
        target.is_verified = False
        target.profile.rejection_reason = payload.review_notes or "Verification rejected."
        doc_status = "rejected"
        create_notification(
            db,
            target.id,
            "Verification Rejected",
            target.profile.rejection_reason,
            "verification",
        )

    db.query(VerificationDocument).filter(
        VerificationDocument.user_id == target.id,
        VerificationDocument.status == "pending",
    ).update(
        {
            "status": doc_status,
            "review_notes": payload.review_notes,
            "reviewed_by": admin_user.id,
            "reviewed_at": utc_now(),
        }
    )

    record_audit(
        db,
        admin_user.id,
        f"USER_VERIFICATION_{payload.decision.upper()}",
        "user",
        str(target.id),
        {"notes": payload.review_notes},
    )
    db.commit()
    db.refresh(target)
    return UserWithProfileOut.model_validate(target)
