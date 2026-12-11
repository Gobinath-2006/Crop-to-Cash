from io import BytesIO
import uuid

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
import qrcode
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import not_found
from app.models.entities import (
    BatchMaterialConsumption,
    CustomerOrder,
    CustomerOrderItem,
    FinishedProduct,
    InventoryLot,
    MaterialCategory,
    ProductTraceabilityEvent,
    ProductionBatch,
    RawMaterialListing,
    RawMaterialOrder,
    User,
)
from app.schemas.manufacturing import TraceabilityJourneyOut, TraceabilityStepOut


router = APIRouter(prefix="/traceability", tags=["Product Traceability & QR Passport"])


def _safe_first_name(full_name: str | None) -> str:
    if not full_name:
        return "Verified Farmer"
    parts = full_name.strip().split()
    return f"{parts[0]} {parts[1][0]}." if len(parts) > 1 else parts[0]


def _build_journey(db: Session, batch: ProductionBatch, product: FinishedProduct | None) -> TraceabilityJourneyOut:
    steps: list[TraceabilityStepOut] = []

    consumptions = (
        db.query(BatchMaterialConsumption)
        .filter(BatchMaterialConsumption.batch_id == batch.id)
        .all()
    )

    seen_sources: set[uuid.UUID] = set()
    for c in consumptions:
        lot = db.query(InventoryLot).filter(InventoryLot.id == c.inventory_lot_id).first()
        if not lot:
            continue
        raw_order = db.query(RawMaterialOrder).filter(RawMaterialOrder.id == lot.source_order_id).first()
        listing = (
            db.query(RawMaterialListing).filter(RawMaterialListing.id == raw_order.listing_id).first()
            if raw_order
            else None
        )
        cat = db.query(MaterialCategory).filter(MaterialCategory.id == lot.material_category_id).first()
        farmer = (
            db.query(User).filter(User.id == raw_order.farmer_id).first()
            if raw_order
            else None
        )
        if listing and listing.id not in seen_sources:
            seen_sources.add(listing.id)
            farmer_alias = _safe_first_name(farmer.profile.full_name if farmer and farmer.profile else None)
            farm_loc = f"{listing.village}, {listing.district}, Tamil Nadu"
            steps.append(
                TraceabilityStepOut(
                    step="FARM_AND_FARMER",
                    title_en="Farm & Verified Farmer Source",
                    title_ta="பண்ணை மற்றும் விவசாயி மூலம்",
                    date=listing.created_at,
                    location=farm_loc,
                    organization=farmer_alias,
                    quantity_info=f"{listing.quantity} {listing.unit} ({cat.name_en if cat else ''})",
                    verified=bool(farmer and farmer.is_verified),
                    metadata={
                        "material_en": cat.name_en if cat else "",
                        "material_ta": cat.name_ta if cat else "",
                        "quality": listing.quality,
                    },
                )
            )
            steps.append(
                TraceabilityStepOut(
                    step="RAW_MATERIAL_LISTING",
                    title_en="Raw Material Listing",
                    title_ta="மூலப்பொருள் பட்டியல்",
                    date=listing.created_at,
                    location=farm_loc,
                    organization=listing.title,
                    quantity_info=f"{listing.quantity} {listing.unit}",
                    verified=True,
                )
            )
        if raw_order:
            buyer = db.query(User).filter(User.id == raw_order.buyer_id).first()
            buyer_org = (
                (buyer.profile.business_name or _safe_first_name(buyer.profile.full_name))
                if buyer and buyer.profile
                else "Verified Buyer"
            )
            buyer_loc = (
                f"{buyer.profile.district}, Tamil Nadu"
                if buyer and buyer.profile and buyer.profile.district
                else "Tamil Nadu"
            )
            steps.append(
                TraceabilityStepOut(
                    step="RAW_MATERIAL_PURCHASE",
                    title_en="Raw Material Purchase & Delivery",
                    title_ta="மூலப்பொருள் கொள்முதல்",
                    date=raw_order.updated_at,
                    location=buyer_loc,
                    organization=buyer_org,
                    batch_number=lot.lot_code,
                    quantity_info=f"{raw_order.quantity} {lot.unit} (Consumed: {c.consumed_quantity} {lot.unit})",
                    verified=bool(buyer and buyer.is_verified),
                )
            )

    mfg = db.query(User).filter(User.id == batch.manufacturer_id).first()
    mfg_org = (
        (mfg.profile.business_name or _safe_first_name(mfg.profile.full_name))
        if mfg and mfg.profile
        else "Verified Manufacturer"
    )
    mfg_loc = (
        f"{mfg.profile.district}, Tamil Nadu"
        if mfg and mfg.profile and mfg.profile.district
        else "Tamil Nadu"
    )
    steps.append(
        TraceabilityStepOut(
            step="PRODUCTION_BATCH",
            title_en="Eco Production Batch",
            title_ta="உற்பத்தித் தொகுதி",
            date=batch.created_at,
            location=mfg_loc,
            organization=mfg_org,
            batch_number=batch.batch_number,
            quantity_info=f"Output: {batch.output_quantity} units",
            verified=bool(mfg and mfg.is_verified),
            metadata={"output_description": batch.output_description},
        )
    )

    if product:
        seller = db.query(User).filter(User.id == product.seller_id).first()
        seller_org = (
            (seller.profile.business_name or _safe_first_name(seller.profile.full_name))
            if seller and seller.profile
            else mfg_org
        )
        steps.append(
            TraceabilityStepOut(
                step="FINISHED_PRODUCT",
                title_en="Finished Eco Product",
                title_ta="தயாரிக்கப்பட்ட பசுமைப் பொருள்",
                date=product.created_at,
                location=mfg_loc,
                organization=seller_org,
                batch_number=batch.batch_number,
                quantity_info=f"{product.name} ({product.category})",
                verified=True,
            )
        )

        # Include non-PII delivery events if customer orders exist
        order_events = (
            db.query(ProductTraceabilityEvent)
            .filter(
                ProductTraceabilityEvent.batch_id == batch.id,
                ProductTraceabilityEvent.event_type == "CUSTOMER_ORDER",
            )
            .limit(3)
            .all()
        )
        for ev in order_events:
            steps.append(
                TraceabilityStepOut(
                    step="CUSTOMER_ORDER_DELIVERY",
                    title_en="Customer Order Fulfilled",
                    title_ta="வாடிக்கையாளர் ஆர்டர்",
                    date=ev.created_at,
                    location=ev.location,
                    organization="Crop to Cash Verified Logistics",
                    batch_number=batch.batch_number,
                    quantity_info=f"Order {ev.event_data.get('order_number', '')}",
                    verified=True,
                )
            )

    return TraceabilityJourneyOut(
        batch_id=batch.id,
        batch_number=batch.batch_number,
        product_id=product.id if product else None,
        product_name=product.name if product else None,
        product_name_ta=product.name_ta if product else None,
        eco_impact_score=product.eco_impact_score if product else None,
        qr_payload=f"crop2cash://trace/batch/{batch.batch_number}",
        steps=steps,
    )


@router.get("/product/{product_id}", response_model=TraceabilityJourneyOut)
def get_product_traceability(product_id: uuid.UUID, db: Session = Depends(get_db)):
    product = (
        db.query(FinishedProduct)
        .filter(FinishedProduct.id == product_id, FinishedProduct.is_deleted.is_(False))
        .first()
    )
    if not product:
        raise not_found("FinishedProduct")
    batch = db.query(ProductionBatch).filter(ProductionBatch.id == product.batch_id).first()
    if not batch:
        raise not_found("ProductionBatch")
    return _build_journey(db, batch, product)


@router.get("/batch/{batch_number}", response_model=TraceabilityJourneyOut)
def get_batch_traceability(batch_number: str, db: Session = Depends(get_db)):
    batch = db.query(ProductionBatch).filter(ProductionBatch.batch_number == batch_number.strip()).first()
    if not batch:
        raise not_found("ProductionBatch")
    product = (
        db.query(FinishedProduct)
        .filter(FinishedProduct.batch_id == batch.id, FinishedProduct.is_deleted.is_(False))
        .first()
    )
    return _build_journey(db, batch, product)


@router.get("/batch/{batch_number}/qr")
def get_batch_qr_png(batch_number: str, db: Session = Depends(get_db)):
    batch = db.query(ProductionBatch).filter(ProductionBatch.batch_number == batch_number.strip()).first()
    if not batch:
        raise not_found("ProductionBatch")
    qr = qrcode.QRCode(box_size=8, border=2)
    qr.add_data(f"crop2cash://trace/batch/{batch.batch_number}")
    qr.make(fit=True)
    img = qr.make_image(fill_color="#164B35", back_color="#FFFFFF")
    buf = BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return StreamingResponse(buf, media_type="image/png")
