from decimal import Decimal
import math
import uuid

from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy import asc, desc, or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import bad_request, forbidden, not_found
from app.integrations.storage import StorageService
from app.models.entities import ListingImage, MaterialCategory, RawMaterialListing, User, UserProfile
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.marketplace import ListingCreateIn, ListingImageOut, ListingOut, ListingUpdateIn
from app.security.auth import get_current_user, require_roles
from app.services.audit import record_audit


router = APIRouter(prefix="/listings", tags=["Raw Material Marketplace"])


def _serialize_listing(db: Session, row: RawMaterialListing) -> ListingOut:
    cat = db.query(MaterialCategory).filter(MaterialCategory.id == row.category_id).first()
    farmer = db.query(User).filter(User.id == row.farmer_id).first()
    farmer_name = farmer.profile.full_name if farmer and farmer.profile else "Farmer"
    return ListingOut(
        id=row.id,
        farmer_id=row.farmer_id,
        category_id=row.category_id,
        ai_scan_id=row.ai_scan_id,
        title=row.title,
        description=row.description,
        quantity=row.quantity,
        available_quantity=row.available_quantity,
        unit=row.unit,
        expected_price=row.expected_price,
        quality=row.quality,
        village=row.village,
        district=row.district,
        availability_date=row.availability_date,
        status=row.status,
        created_at=row.created_at,
        category_key=cat.category_key if cat else None,
        category_name_en=cat.name_en if cat else None,
        category_name_ta=cat.name_ta if cat else None,
        farmer_name=farmer_name,
        farmer_verified=bool(farmer and farmer.is_verified),
        images=[ListingImageOut.model_validate(img) for img in row.images],
    )


@router.get("", response_model=PaginatedResponse[ListingOut])
def list_raw_materials(
    search: str | None = Query(default=None),
    category_key: str | None = Query(default=None),
    category_id: uuid.UUID | None = Query(default=None),
    district: str | None = Query(default=None),
    quality: str | None = Query(default=None),
    min_price: Decimal | None = Query(default=None, ge=0),
    max_price: Decimal | None = Query(default=None, ge=0),
    min_quantity: Decimal | None = Query(default=None, ge=0),
    verified_only: bool = Query(default=False),
    status_filter: str | None = Query(default="active", alias="status"),
    farmer_id: uuid.UUID | None = Query(default=None),
    sort_by: str = Query(default="newest"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=100),
    db: Session = Depends(get_db),
):
    q = (
        db.query(RawMaterialListing)
        .join(MaterialCategory, RawMaterialListing.category_id == MaterialCategory.id)
        .join(User, RawMaterialListing.farmer_id == User.id)
        .outerjoin(UserProfile, UserProfile.user_id == User.id)
        .filter(RawMaterialListing.is_deleted.is_(False))
    )

    if status_filter:
        if status_filter == "all":
            pass
        else:
            q = q.filter(RawMaterialListing.status == status_filter)
    if farmer_id:
        q = q.filter(RawMaterialListing.farmer_id == farmer_id)
    if category_id:
        q = q.filter(RawMaterialListing.category_id == category_id)
    if category_key:
        q = q.filter(MaterialCategory.category_key == category_key)
    if district:
        q = q.filter(RawMaterialListing.district.ilike(f"%{district.strip()}%"))
    if quality:
        q = q.filter(RawMaterialListing.quality.ilike(f"%{quality.strip()}%"))
    if min_price is not None:
        q = q.filter(RawMaterialListing.expected_price >= min_price)
    if max_price is not None:
        q = q.filter(RawMaterialListing.expected_price <= max_price)
    if min_quantity is not None:
        q = q.filter(RawMaterialListing.available_quantity >= min_quantity)
    if verified_only:
        q = q.filter(User.is_verified.is_(True))
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(
            or_(
                RawMaterialListing.title.ilike(term),
                RawMaterialListing.description.ilike(term),
                RawMaterialListing.district.ilike(term),
                RawMaterialListing.village.ilike(term),
                MaterialCategory.name_en.ilike(term),
                MaterialCategory.name_ta.ilike(term),
                UserProfile.full_name.ilike(term),
            )
        )

    if sort_by == "price_asc":
        q = q.order_by(asc(RawMaterialListing.expected_price))
    elif sort_by == "price_desc":
        q = q.order_by(desc(RawMaterialListing.expected_price))
    elif sort_by == "quantity_desc":
        q = q.order_by(desc(RawMaterialListing.available_quantity))
    else:
        q = q.order_by(desc(RawMaterialListing.created_at))

    total = q.count()
    rows = q.offset((page - 1) * page_size).limit(page_size).all()
    return PaginatedResponse(
        items=[_serialize_listing(db, r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
        pages=max(1, math.ceil(total / page_size)),
    )


@router.get("/my", response_model=list[ListingOut])
def my_listings(
    current_user: User = Depends(require_roles("farmer", "admin")),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(RawMaterialListing)
        .filter(
            RawMaterialListing.farmer_id == current_user.id,
            RawMaterialListing.is_deleted.is_(False),
        )
        .order_by(desc(RawMaterialListing.created_at))
        .all()
    )
    return [_serialize_listing(db, r) for r in rows]


@router.get("/{listing_id}", response_model=ListingOut)
def get_listing_detail(listing_id: uuid.UUID, db: Session = Depends(get_db)):
    row = (
        db.query(RawMaterialListing)
        .filter(RawMaterialListing.id == listing_id, RawMaterialListing.is_deleted.is_(False))
        .first()
    )
    if not row:
        raise not_found("Listing")
    return _serialize_listing(db, row)


@router.post("", response_model=ListingOut)
def create_listing(
    payload: ListingCreateIn,
    current_user: User = Depends(require_roles("farmer", "admin")),
    db: Session = Depends(get_db),
):
    cat = db.query(MaterialCategory).filter(MaterialCategory.id == payload.category_id).first()
    if not cat:
        raise not_found("MaterialCategory")

    listing = RawMaterialListing(
        farmer_id=current_user.id,
        category_id=cat.id,
        ai_scan_id=payload.ai_scan_id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        quantity=payload.quantity,
        available_quantity=payload.quantity,
        unit=payload.unit.strip(),
        expected_price=payload.expected_price,
        quality=payload.quality.strip(),
        village=payload.village.strip(),
        district=payload.district.strip(),
        availability_date=payload.availability_date,
        status=payload.status,
    )
    db.add(listing)
    db.flush()

    keys = payload.image_keys or [cat.image_url]
    for key in keys:
        db.add(ListingImage(listing_id=listing.id, storage_key=key, thumbnail_key=key))

    record_audit(db, current_user.id, "LISTING_CREATED", "raw_material_listing", str(listing.id))
    db.commit()
    db.refresh(listing)
    return _serialize_listing(db, listing)


@router.post("/{listing_id}/images", response_model=ListingImageOut)
async def upload_listing_image(
    listing_id: uuid.UUID,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    listing = (
        db.query(RawMaterialListing)
        .filter(RawMaterialListing.id == listing_id, RawMaterialListing.is_deleted.is_(False))
        .first()
    )
    if not listing:
        raise not_found("Listing")
    if listing.farmer_id != current_user.id and current_user.role != "admin":
        raise forbidden()

    raw = await file.read()
    storage = StorageService()
    main_url, thumb_url = storage.save_image_with_thumbnail(
        f"listings/{listing.id}", raw, file.content_type or "image/jpeg"
    )
    img = ListingImage(listing_id=listing.id, storage_key=main_url, thumbnail_key=thumb_url)
    db.add(img)
    db.commit()
    db.refresh(img)
    return ListingImageOut.model_validate(img)


@router.put("/{listing_id}", response_model=ListingOut)
def update_listing(
    listing_id: uuid.UUID,
    payload: ListingUpdateIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    listing = (
        db.query(RawMaterialListing)
        .filter(RawMaterialListing.id == listing_id, RawMaterialListing.is_deleted.is_(False))
        .first()
    )
    if not listing:
        raise not_found("Listing")
    if listing.farmer_id != current_user.id and current_user.role != "admin":
        raise forbidden()

    data = payload.model_dump(exclude_unset=True)
    if "quantity" in data:
        new_qty = data["quantity"]
        sold_qty = listing.quantity - listing.available_quantity
        if new_qty < sold_qty:
            raise bad_request("Quantity cannot be less than already sold quantity.")
        listing.available_quantity = new_qty - sold_qty

    for k, v in data.items():
        setattr(listing, k, v)

    record_audit(db, current_user.id, "LISTING_UPDATED", "raw_material_listing", str(listing.id))
    db.commit()
    db.refresh(listing)
    return _serialize_listing(db, listing)


@router.delete("/{listing_id}", response_model=MessageResponse)
def delete_listing(
    listing_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    listing = (
        db.query(RawMaterialListing)
        .filter(RawMaterialListing.id == listing_id, RawMaterialListing.is_deleted.is_(False))
        .first()
    )
    if not listing:
        raise not_found("Listing")
    if listing.farmer_id != current_user.id and current_user.role != "admin":
        raise forbidden()

    listing.is_deleted = True
    listing.status = "archived"
    db.commit()
    return MessageResponse(message="Listing archived", message_ta="பட்டியல் நீக்கப்பட்டது")
