import csv
from io import StringIO
import uuid

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.entities import (
    AIScan,
    AuditLog,
    BatchMaterialConsumption,
    CustomerOrder,
    FinishedProduct,
    MaterialCategory,
    Notification,
    Payment,
    ProductionBatch,
    Quotation,
    RawMaterialListing,
    RawMaterialOrder,
    User,
    UserProfile,
)
from app.schemas.auth import UserWithProfileOut
from app.schemas.common import MessageResponse
from app.security.auth import get_current_user, require_roles


notifications_router = APIRouter(prefix="/notifications", tags=["Notifications"])
admin_router = APIRouter(prefix="/admin", tags=["Admin"])
analytics_router = APIRouter(prefix="/analytics", tags=["Impact & Analytics"])


@notifications_router.get("")
def list_my_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(desc(Notification.created_at))
        .limit(50)
        .all()
    )
    return [
        {
            "id": str(n.id),
            "title": n.title,
            "message": n.message,
            "notification_type": n.notification_type,
            "is_read": n.is_read,
            "created_at": n.created_at,
        }
        for n in rows
    ]


@notifications_router.post("/{notif_id}/read", response_model=MessageResponse)
def mark_notification_read(
    notif_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.query(Notification)
        .filter(Notification.id == notif_id, Notification.user_id == current_user.id)
        .first()
    )
    if row:
        row.is_read = True
        db.commit()
    return MessageResponse(message="Marked as read")


@analytics_router.get("/impact")
def public_impact_counters(db: Session = Depends(get_db)):
    """Real aggregated database impact figures (no fabricated environmental claims)."""
    waste_traded = db.query(func.coalesce(func.sum(RawMaterialOrder.quantity), 0)).scalar()
    farmer_earnings = db.query(func.coalesce(func.sum(RawMaterialOrder.total_amount), 0)).scalar()
    farmers_connected = (
        db.query(User).filter(User.role == "farmer", User.is_deleted.is_(False)).count()
    )
    products_created = (
        db.query(FinishedProduct).filter(FinishedProduct.is_deleted.is_(False)).count()
    )
    business_partners = (
        db.query(User)
        .filter(
            User.role.in_(["raw_material_buyer", "manufacturer", "seller"]),
            User.is_deleted.is_(False),
        )
        .count()
    )
    batches_completed = db.query(ProductionBatch).count()

    return {
        "waste_recycled_kg": float(waste_traded or 0),
        "farmer_earnings_inr": float(farmer_earnings or 0),
        "farmers_connected": farmers_connected,
        "products_created": products_created,
        "business_partners": business_partners,
        "batches_completed": batches_completed,
        "note": "Aggregated from active database records (includes seeded sample demonstration records).",
    }


@analytics_router.get("/village-impact")
def village_impact_board(db: Session = Depends(get_db)):
    """Aggregate district/village-level activity without exposing individual PII."""
    rows = (
        db.query(
            RawMaterialListing.district,
            func.count(func.distinct(RawMaterialListing.farmer_id)).label("farmers_count"),
            func.coalesce(func.sum(RawMaterialListing.quantity), 0).label("materials_listed_kg"),
        )
        .filter(RawMaterialListing.is_deleted.is_(False))
        .group_by(RawMaterialListing.district)
        .order_by(desc("materials_listed_kg"))
        .all()
    )

    earnings_by_district = dict(
        db.query(
            RawMaterialListing.district,
            func.coalesce(func.sum(RawMaterialOrder.total_amount), 0),
        )
        .join(RawMaterialOrder, RawMaterialOrder.listing_id == RawMaterialListing.id)
        .group_by(RawMaterialListing.district)
        .all()
    )

    return {
        "districts": [
            {
                "district": r.district,
                "farmers_participating": int(r.farmers_count),
                "materials_listed_kg": float(r.materials_listed_kg),
                "estimated_farmer_earnings_inr": float(earnings_by_district.get(r.district, 0) or 0),
            }
            for r in rows
        ]
    }


@analytics_router.get("/dashboard")
def role_dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = current_user.role
    if role == "farmer":
        listings = (
            db.query(RawMaterialListing)
            .filter(RawMaterialListing.farmer_id == current_user.id, RawMaterialListing.is_deleted.is_(False))
            .all()
        )
        pending_quotes = (
            db.query(Quotation)
            .filter(Quotation.farmer_id == current_user.id, Quotation.status == "pending")
            .count()
        )
        confirmed_orders = (
            db.query(RawMaterialOrder)
            .filter(RawMaterialOrder.farmer_id == current_user.id)
            .count()
        )
        earnings = (
            db.query(func.coalesce(func.sum(RawMaterialOrder.total_amount), 0))
            .filter(RawMaterialOrder.farmer_id == current_user.id)
            .scalar()
        )
        return {
            "role": role,
            "total_listings": len(listings),
            "active_listings": sum(1 for l in listings if l.status in ("active", "partially_sold")),
            "total_quantity_available": float(sum(l.available_quantity for l in listings)),
            "total_earnings": float(earnings or 0),
            "pending_quotations": pending_quotes,
            "confirmed_orders": confirmed_orders,
        }

    if role == "raw_material_buyer":
        return {
            "role": role,
            "available_materials": db.query(RawMaterialListing)
            .filter(RawMaterialListing.status.in_(["active", "partially_sold"]), RawMaterialListing.is_deleted.is_(False))
            .count(),
            "quotations_sent": db.query(Quotation).filter(Quotation.buyer_id == current_user.id).count(),
            "accepted_quotations": db.query(Quotation)
            .filter(Quotation.buyer_id == current_user.id, Quotation.status == "accepted")
            .count(),
            "purchase_orders": db.query(RawMaterialOrder).filter(RawMaterialOrder.buyer_id == current_user.id).count(),
        }

    if role == "manufacturer":
        lots = db.query(func.coalesce(func.sum(RawMaterialOrder.quantity), 0)).filter(
            RawMaterialOrder.buyer_id == current_user.id
        ).scalar()
        consumed = (
            db.query(func.coalesce(func.sum(BatchMaterialConsumption.consumed_quantity), 0))
            .join(ProductionBatch, BatchMaterialConsumption.batch_id == ProductionBatch.id)
            .filter(ProductionBatch.manufacturer_id == current_user.id)
            .scalar()
        )
        batches = db.query(ProductionBatch).filter(ProductionBatch.manufacturer_id == current_user.id).count()
        products = db.query(FinishedProduct).filter(
            FinishedProduct.manufacturer_id == current_user.id, FinishedProduct.is_deleted.is_(False)
        ).count()
        return {
            "role": role,
            "raw_materials_purchased_kg": float(lots or 0),
            "waste_utilized_kg": float(consumed or 0),
            "active_production_batches": batches,
            "finished_products": products,
        }

    if role == "seller":
        products = (
            db.query(FinishedProduct)
            .filter(FinishedProduct.seller_id == current_user.id, FinishedProduct.is_deleted.is_(False))
            .all()
        )
        return {
            "role": role,
            "total_products": len(products),
            "total_stock": sum(p.stock for p in products),
            "customer_orders": db.query(CustomerOrder).count(),
        }

    if role == "customer":
        return {
            "role": role,
            "orders_count": db.query(CustomerOrder).filter(CustomerOrder.customer_id == current_user.id).count(),
            "available_products": db.query(FinishedProduct)
            .filter(FinishedProduct.status == "active", FinishedProduct.is_deleted.is_(False))
            .count(),
        }

    # admin
    return {
        "role": "admin",
        "total_users": db.query(User).filter(User.is_deleted.is_(False)).count(),
        "pending_verifications": db.query(UserProfile).filter(UserProfile.verification_status == "pending").count(),
        "raw_listings": db.query(RawMaterialListing).filter(RawMaterialListing.is_deleted.is_(False)).count(),
        "finished_products": db.query(FinishedProduct).filter(FinishedProduct.is_deleted.is_(False)).count(),
        "raw_orders": db.query(RawMaterialOrder).count(),
        "customer_orders": db.query(CustomerOrder).count(),
        "ai_scans": db.query(AIScan).count(),
    }


@admin_router.get("/overview")
def admin_overview(
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    category_counts = (
        db.query(MaterialCategory.name_en, func.count(RawMaterialListing.id))
        .outerjoin(RawMaterialListing, RawMaterialListing.category_id == MaterialCategory.id)
        .group_by(MaterialCategory.name_en)
        .all()
    )
    return {
        "users_total": db.query(User).filter(User.is_deleted.is_(False)).count(),
        "pending_verifications": db.query(UserProfile).filter(UserProfile.verification_status == "pending").count(),
        "listings_total": db.query(RawMaterialListing).filter(RawMaterialListing.is_deleted.is_(False)).count(),
        "raw_orders_total": db.query(RawMaterialOrder).count(),
        "customer_orders_total": db.query(CustomerOrder).count(),
        "payments_captured": db.query(Payment).filter(Payment.status == "captured").count(),
        "ai_scans_total": db.query(AIScan).count(),
        "materials_by_category": [{"category": name, "count": cnt} for name, cnt in category_counts],
    }


@admin_router.get("/users", response_model=list[UserWithProfileOut])
def admin_list_users(
    role: str | None = None,
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    q = db.query(User).filter(User.is_deleted.is_(False))
    if role:
        q = q.filter(User.role == role)
    users = q.order_by(desc(User.created_at)).limit(100).all()
    return [UserWithProfileOut.model_validate(u) for u in users]


@admin_router.get("/ai-scans")
def admin_list_ai_scans(
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    scans = db.query(AIScan).order_by(desc(AIScan.created_at)).limit(50).all()
    return [
        {
            "id": str(s.id),
            "farmer_id": str(s.farmer_id) if s.farmer_id else None,
            "confidence": float(s.confidence),
            "is_demo_fallback": s.is_demo_fallback,
            "result_json": s.result_json,
            "created_at": s.created_at,
        }
        for s in scans
    ]


@admin_router.get("/audit-logs")
def admin_audit_logs(
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    logs = db.query(AuditLog).order_by(desc(AuditLog.created_at)).limit(100).all()
    return [
        {
            "id": str(l.id),
            "actor_id": str(l.actor_id) if l.actor_id else None,
            "action": l.action,
            "entity_type": l.entity_type,
            "entity_id": l.entity_id,
            "metadata": l.metadata_json,
            "created_at": l.created_at,
        }
        for l in logs
    ]


@admin_router.get("/reports/orders.csv")
def export_orders_csv(
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["OrderType", "OrderID", "AmountINR", "Status", "CreatedAt"])

    for ro in db.query(RawMaterialOrder).all():
        writer.writerow(["RAW_MATERIAL", str(ro.id), str(ro.total_amount), ro.order_status, ro.created_at.isoformat()])
    for co in db.query(CustomerOrder).all():
        writer.writerow(["CUSTOMER", co.order_number, str(co.total_amount), co.order_status, co.created_at.isoformat()])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=crop_to_cash_orders.csv"},
    )
