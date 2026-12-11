from decimal import Decimal
import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import not_found
from app.models.entities import MaterialCategory, RawMaterialListing, RawMaterialOrder
from app.schemas.marketplace import MaterialCategoryOut


router = APIRouter(prefix="/categories", tags=["Categories & Price Estimator"])


@router.get("", response_model=list[MaterialCategoryOut])
def list_categories(db: Session = Depends(get_db)):
    cats = (
        db.query(MaterialCategory)
        .filter(MaterialCategory.is_active.is_(True))
        .order_by(MaterialCategory.name_en.asc())
        .all()
    )
    return [MaterialCategoryOut.model_validate(c) for c in cats]


@router.get("/price-estimate")
def smart_price_estimator(
    category_id: uuid.UUID,
    quantity_kg: Decimal = Query(..., gt=0),
    quality: str = Query(default="Grade A"),
    district: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    cat = db.query(MaterialCategory).filter(MaterialCategory.id == category_id).first()
    if not cat:
        raise not_found("MaterialCategory")

    # Query historical orders / active listings for real platform reference
    avg_order_price = (
        db.query(func.avg(RawMaterialOrder.unit_price))
        .join(RawMaterialListing, RawMaterialOrder.listing_id == RawMaterialListing.id)
        .filter(RawMaterialListing.category_id == category_id)
        .scalar()
    )
    listing_q = db.query(func.avg(RawMaterialListing.expected_price)).filter(
        RawMaterialListing.category_id == category_id,
        RawMaterialListing.is_deleted.is_(False),
    )
    if district:
        listing_q = listing_q.filter(RawMaterialListing.district.ilike(f"%{district}%"))
    avg_listing_price = listing_q.scalar()

    quality_factor = Decimal("1.08") if "A" in quality.upper() else Decimal("0.92")
    low_rate = (cat.indicative_min_price * quality_factor).quantize(Decimal("0.01"))
    high_rate = (cat.indicative_max_price * quality_factor).quantize(Decimal("0.01"))

    if avg_order_price is not None:
        mid_rate = Decimal(str(avg_order_price)).quantize(Decimal("0.01"))
    elif avg_listing_price is not None:
        mid_rate = Decimal(str(avg_listing_price)).quantize(Decimal("0.01"))
    else:
        mid_rate = ((low_rate + high_rate) / Decimal("2")).quantize(Decimal("0.01"))

    return {
        "category_key": cat.category_key,
        "name_en": cat.name_en,
        "name_ta": cat.name_ta,
        "district": district or "All Tamil Nadu",
        "quality": quality,
        "quantity_kg": float(quantity_kg),
        "indicative_rate_per_kg": {
            "low": float(low_rate),
            "average": float(mid_rate),
            "high": float(high_rate),
        },
        "estimated_total_inr": {
            "low": float((low_rate * quantity_kg).quantize(Decimal("0.01"))),
            "average": float((mid_rate * quantity_kg).quantize(Decimal("0.01"))),
            "high": float((high_rate * quantity_kg).quantize(Decimal("0.01"))),
        },
        "disclaimer": (
            "Estimates, not guarantees. Transport, moisture, handling, and local demand "
            "affect final negotiated transaction values."
        ),
        "disclaimer_ta": "மதிப்பீடுகள் மட்டுமே; போக்குவரத்து மற்றும் ஈரப்பதம் பொறுத்து விலை மாறுபடும்.",
    }
