from fastapi import APIRouter

from app.api.v1.admin_analytics import admin_router, analytics_router, notifications_router
from app.api.v1.auth import router as auth_router
from app.api.v1.categories import router as categories_router
from app.api.v1.commerce import cart_router, checkout_router, payments_router, wishlist_router
from app.api.v1.enquiries_quotations import (
    enquiries_router,
    quotations_router,
    raw_orders_router,
)
from app.api.v1.listings import router as listings_router
from app.api.v1.manufacturing import batches_router, inventory_router, products_router
from app.api.v1.scan import router as scan_router
from app.api.v1.traceability import router as traceability_router
from app.api.v1.users import profiles_router, users_router, verifications_router


api_v1_router = APIRouter()
api_v1_router.include_router(auth_router)
api_v1_router.include_router(users_router)
api_v1_router.include_router(profiles_router)
api_v1_router.include_router(verifications_router)
api_v1_router.include_router(categories_router)
api_v1_router.include_router(scan_router)
api_v1_router.include_router(listings_router)
api_v1_router.include_router(enquiries_router)
api_v1_router.include_router(quotations_router)
api_v1_router.include_router(raw_orders_router)
api_v1_router.include_router(inventory_router)
api_v1_router.include_router(batches_router)
api_v1_router.include_router(products_router)
api_v1_router.include_router(cart_router)
api_v1_router.include_router(wishlist_router)
api_v1_router.include_router(checkout_router)
api_v1_router.include_router(payments_router)
api_v1_router.include_router(traceability_router)
api_v1_router.include_router(notifications_router)
api_v1_router.include_router(admin_router)
api_v1_router.include_router(analytics_router)
