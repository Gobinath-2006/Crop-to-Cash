from decimal import Decimal
import math
import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import asc, desc, or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import bad_request, forbidden, not_found
from app.models.entities import (
    BatchMaterialConsumption,
    FinishedProduct,
    InventoryLot,
    MaterialCategory,
    ProductImage,
    ProductTraceabilityEvent,
    ProductionBatch,
    RawMaterialListing,
    RawMaterialOrder,
    User,
)
from app.schemas.common import PaginatedResponse
from app.schemas.manufacturing import (
    BatchConsumptionOut,
    FinishedProductCreateIn,
    FinishedProductOut,
    FinishedProductUpdateIn,
    InventoryLotOut,
    ProductImageOut,
    ProductionBatchCreateIn,
    ProductionBatchOut,
)
from app.security.auth import get_current_user, require_roles
from app.services.audit import record_audit


inventory_router = APIRouter(prefix="/inventory", tags=["Manufacturer Inventory"])
batches_router = APIRouter(prefix="/batches", tags=["Production Batches"])
products_router = APIRouter(prefix="/products", tags=["Finished Product Marketplace"])


def _org_name(db: Session, user_id: uuid.UUID) -> str:
    u = db.query(User).filter(User.id == user_id).first()
    if not u or not u.profile:
        return "Partner"
    return u.profile.business_name or u.profile.full_name or "Partner"


def _serialize_product(db: Session, p: FinishedProduct) -> FinishedProductOut:
    batch = db.query(ProductionBatch).filter(ProductionBatch.id == p.batch_id).first()
    mfg = db.query(User).filter(User.id == p.manufacturer_id).first()
    seller = db.query(User).filter(User.id == p.seller_id).first()
    return FinishedProductOut(
        id=p.id,
        manufacturer_id=p.manufacturer_id,
        seller_id=p.seller_id,
        batch_id=p.batch_id,
        name=p.name,
        name_ta=p.name_ta,
        description=p.description,
        category=p.category,
        price=p.price,
        stock=p.stock,
        rating=p.rating,
        eco_impact_score=p.eco_impact_score,
        status=p.status,
        created_at=p.created_at,
        batch_number=batch.batch_number if batch else None,
        manufacturer_name=(mfg.profile.business_name or mfg.profile.full_name) if mfg and mfg.profile else None,
        seller_name=(seller.profile.business_name or seller.profile.full_name) if seller and seller.profile else None,
        verified_origin=bool(mfg and mfg.is_verified),
        images=[ProductImageOut.model_validate(img) for img in p.images],
    )


@inventory_router.get("", response_model=list[InventoryLotOut])
def list_my_inventory(
    current_user: User = Depends(require_roles("manufacturer", "admin")),
    db: Session = Depends(get_db),
):
    q = db.query(InventoryLot)
    if current_user.role != "admin":
        q = q.filter(InventoryLot.manufacturer_id == current_user.id)
    lots = q.order_by(desc(InventoryLot.received_at)).all()
    out = []
    for lot in lots:
        cat = db.query(MaterialCategory).filter(MaterialCategory.id == lot.material_category_id).first()
        out.append(
            InventoryLotOut(
                id=lot.id,
                manufacturer_id=lot.manufacturer_id,
                source_order_id=lot.source_order_id,
                material_category_id=lot.material_category_id,
                lot_code=lot.lot_code,
                initial_quantity=lot.initial_quantity,
                available_quantity=lot.available_quantity,
                unit=lot.unit,
                received_at=lot.received_at,
                category_name_en=cat.name_en if cat else None,
                category_name_ta=cat.name_ta if cat else None,
            )
        )
    return out


@batches_router.get("", response_model=list[ProductionBatchOut])
def list_production_batches(
    current_user: User = Depends(require_roles("manufacturer", "seller", "admin")),
    db: Session = Depends(get_db),
):
    q = db.query(ProductionBatch)
    if current_user.role == "manufacturer":
        q = q.filter(ProductionBatch.manufacturer_id == current_user.id)
    rows = q.order_by(desc(ProductionBatch.created_at)).all()
    return [
        ProductionBatchOut(
            id=b.id,
            manufacturer_id=b.manufacturer_id,
            batch_number=b.batch_number,
            production_date=b.production_date,
            output_description=b.output_description,
            output_quantity=b.output_quantity,
            waste_quantity=b.waste_quantity,
            image_key=b.image_key,
            status=b.status,
            created_at=b.created_at,
            consumptions=[BatchConsumptionOut.model_validate(c) for c in b.consumptions],
        )
        for b in rows
    ]


@batches_router.post("", response_model=ProductionBatchOut)
def create_production_batch(
    payload: ProductionBatchCreateIn,
    current_user: User = Depends(require_roles("manufacturer", "admin")),
    db: Session = Depends(get_db),
):
    # Validate and lock each source inventory lot in a transaction
    consumed_records: list[tuple[InventoryLot, Decimal]] = []
    seen_lots: set[uuid.UUID] = set()
    for item in payload.consumptions:
        if item.inventory_lot_id in seen_lots:
            raise bad_request("Duplicate inventory_lot_id in single batch consumption list.")
        seen_lots.add(item.inventory_lot_id)

        lot = (
            db.query(InventoryLot)
            .filter(InventoryLot.id == item.inventory_lot_id)
            .with_for_update()
            .first()
        )
        if not lot:
            raise not_found("InventoryLot")
        if lot.manufacturer_id != current_user.id and current_user.role != "admin":
            raise forbidden("Cannot consume inventory belonging to another manufacturer.")
        if item.consumed_quantity > lot.available_quantity:
            raise bad_request(
                f"Insufficient inventory in lot {lot.lot_code}: available {lot.available_quantity}, requested {item.consumed_quantity}.",
                "கையிருப்பு அளவு போதாது.",
            )
        consumed_records.append((lot, item.consumed_quantity))

    batch_count = db.query(ProductionBatch).count() + 1
    batch_number = f"BATCH-C2C-2026-{batch_count:04d}"
    while db.query(ProductionBatch).filter(ProductionBatch.batch_number == batch_number).first():
        batch_count += 1
        batch_number = f"BATCH-C2C-2026-{batch_count:04d}"

    batch = ProductionBatch(
        manufacturer_id=current_user.id,
        batch_number=batch_number,
        production_date=payload.production_date,
        output_description=payload.output_description.strip(),
        output_quantity=payload.output_quantity,
        waste_quantity=payload.waste_quantity,
        image_key=payload.image_key,
        status="completed",
    )
    db.add(batch)
    db.flush()

    total_consumed = Decimal("0.00")
    for lot, qty in consumed_records:
        lot.available_quantity = (lot.available_quantity - qty).quantize(Decimal("0.01"))
        total_consumed += qty
        db.add(
            BatchMaterialConsumption(
                batch_id=batch.id,
                inventory_lot_id=lot.id,
                consumed_quantity=qty,
            )
        )

    mfg_loc = (
        f"{current_user.profile.district or 'Tamil Nadu'}, Tamil Nadu"
        if current_user.profile
        else "Tamil Nadu"
    )
    db.add(
        ProductTraceabilityEvent(
            product_id=None,
            batch_id=batch.id,
            event_type="PRODUCTION_BATCH",
            location=mfg_loc,
            event_data={
                "batch_number": batch.batch_number,
                "manufacturer_org": _org_name(db, current_user.id),
                "consumed_kg": float(total_consumed),
                "output_units": float(payload.output_quantity),
            },
        )
    )
    record_audit(db, current_user.id, "PRODUCTION_BATCH_CREATED", "production_batch", str(batch.id))
    db.commit()
    db.refresh(batch)

    return ProductionBatchOut(
        id=batch.id,
        manufacturer_id=batch.manufacturer_id,
        batch_number=batch.batch_number,
        production_date=batch.production_date,
        output_description=batch.output_description,
        output_quantity=batch.output_quantity,
        waste_quantity=batch.waste_quantity,
        image_key=batch.image_key,
        status=batch.status,
        created_at=batch.created_at,
        consumptions=[BatchConsumptionOut.model_validate(c) for c in batch.consumptions],
    )


@products_router.get("", response_model=PaginatedResponse[FinishedProductOut])
def list_finished_products(
    search: str | None = Query(default=None),
    category: str | None = Query(default=None),
    min_price: Decimal | None = Query(default=None, ge=0),
    max_price: Decimal | None = Query(default=None, ge=0),
    sort_by: str = Query(default="popular"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=100),
    db: Session = Depends(get_db),
):
    q = db.query(FinishedProduct).filter(
        FinishedProduct.is_deleted.is_(False),
        FinishedProduct.status == "active",
    )
    if category:
        q = q.filter(FinishedProduct.category.ilike(f"%{category.strip()}%"))
    if min_price is not None:
        q = q.filter(FinishedProduct.price >= min_price)
    if max_price is not None:
        q = q.filter(FinishedProduct.price <= max_price)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(
            or_(
                FinishedProduct.name.ilike(term),
                FinishedProduct.name_ta.ilike(term),
                FinishedProduct.description.ilike(term),
                FinishedProduct.category.ilike(term),
            )
        )

    if sort_by == "price_asc":
        q = q.order_by(asc(FinishedProduct.price))
    elif sort_by == "price_desc":
        q = q.order_by(desc(FinishedProduct.price))
    elif sort_by == "newest":
        q = q.order_by(desc(FinishedProduct.created_at))
    else:
        q = q.order_by(desc(FinishedProduct.rating), desc(FinishedProduct.created_at))

    total = q.count()
    rows = q.offset((page - 1) * page_size).limit(page_size).all()
    return PaginatedResponse(
        items=[_serialize_product(db, r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
        pages=max(1, math.ceil(total / page_size)),
    )


@products_router.get("/{product_id}", response_model=FinishedProductOut)
def get_finished_product(product_id: uuid.UUID, db: Session = Depends(get_db)):
    row = (
        db.query(FinishedProduct)
        .filter(FinishedProduct.id == product_id, FinishedProduct.is_deleted.is_(False))
        .first()
    )
    if not row:
        raise not_found("FinishedProduct")
    return _serialize_product(db, row)


@products_router.post("", response_model=FinishedProductOut)
def create_finished_product(
    payload: FinishedProductCreateIn,
    current_user: User = Depends(require_roles("manufacturer", "seller", "admin")),
    db: Session = Depends(get_db),
):
    batch = db.query(ProductionBatch).filter(ProductionBatch.id == payload.batch_id).first()
    if not batch:
        raise not_found("ProductionBatch")
    if current_user.role == "manufacturer" and batch.manufacturer_id != current_user.id:
        raise forbidden("You can only create products from your own production batches.")

    seller_id = payload.seller_id or current_user.id
    product = FinishedProduct(
        manufacturer_id=batch.manufacturer_id,
        seller_id=seller_id,
        batch_id=batch.id,
        name=payload.name.strip(),
        name_ta=payload.name_ta.strip(),
        description=payload.description.strip(),
        category=payload.category.strip(),
        price=payload.price,
        stock=payload.stock,
        eco_impact_score=payload.eco_impact_score,
        status="active" if payload.stock > 0 else "out_of_stock",
    )
    db.add(product)
    db.flush()

    keys = payload.image_keys or ["assets/images/materials/coconut_husk.jpg"]
    for key in keys:
        db.add(ProductImage(product_id=product.id, storage_key=key, thumbnail_key=key))

    db.add(
        ProductTraceabilityEvent(
            product_id=product.id,
            batch_id=batch.id,
            event_type="FINISHED_PRODUCT",
            location=current_user.profile.district if current_user.profile and current_user.profile.district else "Tamil Nadu",
            event_data={
                "product_name": product.name,
                "seller_org": _org_name(db, seller_id),
                "batch_number": batch.batch_number,
            },
        )
    )
    record_audit(db, current_user.id, "FINISHED_PRODUCT_CREATED", "finished_product", str(product.id))
    db.commit()
    db.refresh(product)
    return _serialize_product(db, product)


@products_router.put("/{product_id}", response_model=FinishedProductOut)
def update_finished_product(
    product_id: uuid.UUID,
    payload: FinishedProductUpdateIn,
    current_user: User = Depends(require_roles("manufacturer", "seller", "admin")),
    db: Session = Depends(get_db),
):
    product = (
        db.query(FinishedProduct)
        .filter(FinishedProduct.id == product_id, FinishedProduct.is_deleted.is_(False))
        .first()
    )
    if not product:
        raise not_found("FinishedProduct")
    if current_user.id not in (product.seller_id, product.manufacturer_id) and current_user.role != "admin":
        raise forbidden()

    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(product, k, v)
    if product.stock == 0 and product.status == "active":
        product.status = "out_of_stock"

    db.commit()
    db.refresh(product)
    return _serialize_product(db, product)
