from datetime import timedelta
from decimal import Decimal
import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import desc, or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import bad_request, forbidden, not_found
from app.integrations.notifications import create_notification
from app.models.entities import (
    Enquiry,
    InventoryLot,
    Quotation,
    RawMaterialListing,
    RawMaterialOrder,
    User,
)
from app.schemas.marketplace import (
    EnquiryCreateIn,
    EnquiryOut,
    QuotationCreateIn,
    QuotationOut,
    RawMaterialOrderOut,
    RawOrderStatusUpdateIn,
)
from app.security.auth import get_current_user, require_roles, utc_now
from app.services.audit import record_audit


enquiries_router = APIRouter(prefix="/enquiries", tags=["Enquiries"])
quotations_router = APIRouter(prefix="/quotations", tags=["Quotations"])
raw_orders_router = APIRouter(prefix="/raw-orders", tags=["Raw Material Orders"])


def _user_label(db: Session, user_id: uuid.UUID) -> str:
    u = db.query(User).filter(User.id == user_id).first()
    if not u or not u.profile:
        return "User"
    return u.profile.business_name or u.profile.full_name or "User"


def _serialize_quotation(db: Session, q: Quotation) -> QuotationOut:
    listing = db.query(RawMaterialListing).filter(RawMaterialListing.id == q.listing_id).first()
    return QuotationOut(
        id=q.id,
        listing_id=q.listing_id,
        buyer_id=q.buyer_id,
        farmer_id=q.farmer_id,
        quantity=q.quantity,
        proposed_price=q.proposed_price,
        notes=q.notes,
        status=q.status,
        expires_at=q.expires_at,
        created_at=q.created_at,
        listing_title=listing.title if listing else None,
        buyer_name=_user_label(db, q.buyer_id),
        farmer_name=_user_label(db, q.farmer_id),
    )


def _serialize_raw_order(db: Session, o: RawMaterialOrder) -> RawMaterialOrderOut:
    listing = db.query(RawMaterialListing).filter(RawMaterialListing.id == o.listing_id).first()
    return RawMaterialOrderOut(
        id=o.id,
        quotation_id=o.quotation_id,
        listing_id=o.listing_id,
        buyer_id=o.buyer_id,
        farmer_id=o.farmer_id,
        quantity=o.quantity,
        unit_price=o.unit_price,
        total_amount=o.total_amount,
        order_status=o.order_status,
        created_at=o.created_at,
        updated_at=o.updated_at,
        listing_title=listing.title if listing else None,
        buyer_name=_user_label(db, o.buyer_id),
        farmer_name=_user_label(db, o.farmer_id),
    )


@enquiries_router.post("", response_model=EnquiryOut)
def send_enquiry(
    payload: EnquiryCreateIn,
    current_user: User = Depends(require_roles("raw_material_buyer", "manufacturer", "admin")),
    db: Session = Depends(get_db),
):
    listing = (
        db.query(RawMaterialListing)
        .filter(RawMaterialListing.id == payload.listing_id, RawMaterialListing.is_deleted.is_(False))
        .first()
    )
    if not listing:
        raise not_found("Listing")

    enq = Enquiry(
        listing_id=listing.id,
        buyer_id=current_user.id,
        message=payload.message.strip(),
        status="open",
    )
    db.add(enq)
    create_notification(
        db,
        listing.farmer_id,
        "New Material Enquiry",
        f"New enquiry on '{listing.title}' from {_user_label(db, current_user.id)}.",
        "enquiry",
    )
    db.commit()
    db.refresh(enq)
    return EnquiryOut.model_validate(enq)


@enquiries_router.get("", response_model=list[EnquiryOut])
def list_my_enquiries(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == "admin":
        rows = db.query(Enquiry).order_by(desc(Enquiry.created_at)).all()
    else:
        rows = (
            db.query(Enquiry)
            .join(RawMaterialListing, Enquiry.listing_id == RawMaterialListing.id)
            .filter(
                or_(
                    Enquiry.buyer_id == current_user.id,
                    RawMaterialListing.farmer_id == current_user.id,
                )
            )
            .order_by(desc(Enquiry.created_at))
            .all()
        )
    return [EnquiryOut.model_validate(r) for r in rows]


@quotations_router.post("", response_model=QuotationOut)
def create_quotation(
    payload: QuotationCreateIn,
    current_user: User = Depends(require_roles("raw_material_buyer", "manufacturer", "admin")),
    db: Session = Depends(get_db),
):
    listing = (
        db.query(RawMaterialListing)
        .filter(RawMaterialListing.id == payload.listing_id, RawMaterialListing.is_deleted.is_(False))
        .first()
    )
    if not listing or listing.status in ("sold_out", "archived"):
        raise bad_request("Listing is no longer available for quotations.")
    if payload.quantity > listing.available_quantity:
        raise bad_request(
            f"Requested quantity ({payload.quantity}) exceeds available stock ({listing.available_quantity}).",
            "கோரப்பட்ட அளவு கையிருப்பை விட அதிகம்.",
        )

    quotation = Quotation(
        listing_id=listing.id,
        buyer_id=current_user.id,
        farmer_id=listing.farmer_id,
        quantity=payload.quantity,
        proposed_price=payload.proposed_price,
        notes=payload.notes,
        status="pending",
        expires_at=utc_now() + timedelta(days=7),
    )
    db.add(quotation)
    create_notification(
        db,
        listing.farmer_id,
        "New Quotation Received",
        f"Quotation for {payload.quantity} {listing.unit} at Rs.{payload.proposed_price}/{listing.unit}.",
        "quotation",
    )
    record_audit(db, current_user.id, "QUOTATION_CREATED", "quotation", str(quotation.id))
    db.commit()
    db.refresh(quotation)
    return _serialize_quotation(db, quotation)


@quotations_router.get("", response_model=list[QuotationOut])
def list_quotations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Quotation)
    if current_user.role != "admin":
        q = q.filter(
            or_(
                Quotation.buyer_id == current_user.id,
                Quotation.farmer_id == current_user.id,
            )
        )
    rows = q.order_by(desc(Quotation.created_at)).all()
    return [_serialize_quotation(db, r) for r in rows]


@quotations_router.post("/{quotation_id}/accept", response_model=RawMaterialOrderOut)
def accept_quotation(
    quotation_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    quotation = db.query(Quotation).filter(Quotation.id == quotation_id).first()
    if not quotation:
        raise not_found("Quotation")
    if quotation.farmer_id != current_user.id and current_user.role != "admin":
        raise forbidden()
    if quotation.status != "pending":
        raise bad_request(f"Quotation already '{quotation.status}'.")

    listing = (
        db.query(RawMaterialListing)
        .filter(RawMaterialListing.id == quotation.listing_id)
        .with_for_update()
        .first()
    )
    if not listing or listing.available_quantity < quotation.quantity:
        raise bad_request("Insufficient available quantity on listing.")

    listing.available_quantity = (listing.available_quantity - quotation.quantity).quantize(Decimal("0.01"))
    listing.status = "sold_out" if listing.available_quantity == 0 else "partially_sold"
    quotation.status = "accepted"

    total_amount = (quotation.quantity * quotation.proposed_price).quantize(Decimal("0.01"))
    order = RawMaterialOrder(
        quotation_id=quotation.id,
        listing_id=listing.id,
        buyer_id=quotation.buyer_id,
        farmer_id=quotation.farmer_id,
        quantity=quotation.quantity,
        unit_price=quotation.proposed_price,
        total_amount=total_amount,
        order_status="accepted",
    )
    db.add(order)
    db.flush()

    create_notification(
        db,
        quotation.buyer_id,
        "Quotation Accepted",
        f"Your quotation for '{listing.title}' was accepted. Order created.",
        "order",
    )
    record_audit(db, current_user.id, "QUOTATION_ACCEPTED", "raw_material_order", str(order.id))
    db.commit()
    db.refresh(order)
    return _serialize_raw_order(db, order)


@quotations_router.post("/{quotation_id}/reject", response_model=QuotationOut)
def reject_quotation(
    quotation_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    quotation = db.query(Quotation).filter(Quotation.id == quotation_id).first()
    if not quotation:
        raise not_found("Quotation")
    if quotation.farmer_id != current_user.id and current_user.role != "admin":
        raise forbidden()
    if quotation.status != "pending":
        raise bad_request(f"Quotation already '{quotation.status}'.")

    quotation.status = "rejected"
    create_notification(
        db,
        quotation.buyer_id,
        "Quotation Declined",
        "Your quotation was declined by the farmer.",
        "quotation",
    )
    db.commit()
    db.refresh(quotation)
    return _serialize_quotation(db, quotation)


@raw_orders_router.get("", response_model=list[RawMaterialOrderOut])
def list_raw_orders(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(RawMaterialOrder)
    if current_user.role != "admin":
        q = q.filter(
            or_(
                RawMaterialOrder.buyer_id == current_user.id,
                RawMaterialOrder.farmer_id == current_user.id,
            )
        )
    rows = q.order_by(desc(RawMaterialOrder.created_at)).all()
    return [_serialize_raw_order(db, r) for r in rows]


@raw_orders_router.patch("/{order_id}/status", response_model=RawMaterialOrderOut)
def update_raw_order_status(
    order_id: uuid.UUID,
    payload: RawOrderStatusUpdateIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = db.query(RawMaterialOrder).filter(RawMaterialOrder.id == order_id).first()
    if not order:
        raise not_found("RawMaterialOrder")
    if current_user.id not in (order.farmer_id, order.buyer_id) and current_user.role != "admin":
        raise forbidden()

    # Prevent moving out of cancelled/delivered
    if order.order_status in ("cancelled", "delivered"):
        raise bad_request(f"Order in final status '{order.order_status}' cannot be changed.")

    order.order_status = payload.order_status

    # When delivered to a manufacturer (or buyer), record inventory lot automatically (once)
    if payload.order_status == "delivered":
        existing_lot = (
            db.query(InventoryLot).filter(InventoryLot.source_order_id == order.id).first()
        )
        if not existing_lot:
            listing = db.query(RawMaterialListing).filter(RawMaterialListing.id == order.listing_id).first()
            buyer = db.query(User).filter(User.id == order.buyer_id).first()
            if buyer and buyer.role in ("manufacturer", "raw_material_buyer") and listing:
                lot_count = db.query(InventoryLot).count() + 1
                lot = InventoryLot(
                    manufacturer_id=buyer.id,
                    source_order_id=order.id,
                    material_category_id=listing.category_id,
                    lot_code=f"LOT-C2C-2026-{lot_count:04d}",
                    initial_quantity=order.quantity,
                    available_quantity=order.quantity,
                    unit=listing.unit,
                )
                db.add(lot)

    create_notification(
        db,
        order.buyer_id if current_user.id == order.farmer_id else order.farmer_id,
        "Raw Material Order Updated",
        f"Order status updated to '{payload.order_status}'.",
        "order",
    )
    record_audit(
        db,
        current_user.id,
        "RAW_ORDER_STATUS_UPDATED",
        "raw_material_order",
        str(order.id),
        {"status": payload.order_status},
    )
    db.commit()
    db.refresh(order)
    return _serialize_raw_order(db, order)
