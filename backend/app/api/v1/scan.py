from decimal import Decimal
from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import not_found
from app.integrations.gemini_vision import DISCLAIMER_EN, DISCLAIMER_TA, GeminiVisionService
from app.integrations.storage import StorageService
from app.models.entities import AIScan, MaterialCategory, User, UserProfile
from app.schemas.marketplace import MatchedBuyerOut, ScanResponseOut
from app.security.auth import get_optional_user


router = APIRouter(prefix="/scan", tags=["AI Waste Scanner"])


@router.post("", response_model=ScanResponseOut)
async def scan_agricultural_waste(
    file: UploadFile = File(...),
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    raw_bytes = await file.read()
    content_type = file.content_type or "image/jpeg"

    storage = StorageService()
    image_url, _ = storage.save_image_with_thumbnail("ai_scans", raw_bytes, content_type)

    vision = GeminiVisionService()
    ai_out = await vision.identify_material(
        image_bytes=raw_bytes,
        mime_type="image/jpeg",
        filename_hint=file.filename or "",
    )

    category = (
        db.query(MaterialCategory)
        .filter(MaterialCategory.category_key == ai_out.material_key)
        .first()
    )
    if not category:
        category = db.query(MaterialCategory).first()
    if not category:
        raise not_found("MaterialCategory")

    # Smart Buyer Matching using verified database buyers & manufacturers (never fabricated)
    matched_users = (
        db.query(User)
        .join(UserProfile, UserProfile.user_id == User.id)
        .filter(
            User.role.in_(["raw_material_buyer", "manufacturer"]),
            User.is_active.is_(True),
            User.is_verified.is_(True),
            User.is_deleted.is_(False),
        )
        .limit(5)
        .all()
    )

    matched_buyers = [
        MatchedBuyerOut(
            buyer_id=u.id,
            business_name=u.profile.business_name or u.profile.full_name,
            district=u.profile.district or "Tamil Nadu",
            category=u.profile.business_category,
            is_verified=u.is_verified,
        )
        for u in matched_users
        if u.profile
    ]

    result_payload = {
        "material_key": category.category_key,
        "name_en": category.name_en,
        "name_ta": category.name_ta,
        "confidence": ai_out.confidence,
        "possible_uses": category.possible_uses_json,
        "estimated_min_price_per_kg": float(category.indicative_min_price),
        "estimated_max_price_per_kg": float(category.indicative_max_price),
        "quality_suggestion": ai_out.quality_suggestion,
        "is_demo_fallback": ai_out.is_demo_fallback,
        "fallback_reason": ai_out.fallback_reason,
    }

    scan_row = AIScan(
        farmer_id=current_user.id if current_user else None,
        image_key=image_url,
        material_category_id=category.id,
        confidence=Decimal(str(ai_out.confidence)),
        result_json=result_payload,
        is_demo_fallback=ai_out.is_demo_fallback,
    )
    db.add(scan_row)
    db.commit()
    db.refresh(scan_row)

    return ScanResponseOut(
        scan_id=scan_row.id,
        category_id=category.id,
        material_key=category.category_key,
        name_en=category.name_en,
        name_ta=category.name_ta,
        confidence=ai_out.confidence,
        low_confidence_warning=ai_out.confidence < 65.0,
        image_url=image_url,
        possible_uses=list(category.possible_uses_json or []),
        estimated_min_price_per_kg=category.indicative_min_price,
        estimated_max_price_per_kg=category.indicative_max_price,
        quality_suggestion=ai_out.quality_suggestion,
        matched_buyers=matched_buyers,
        recommendation_disclaimer=DISCLAIMER_EN,
        recommendation_disclaimer_ta=DISCLAIMER_TA,
        is_demo_fallback=ai_out.is_demo_fallback,
        fallback_reason=ai_out.fallback_reason,
    )
