# Crop to Cash — Test Plan & Coverage

## Backend Pytest Suite (`backend/tests/test_end_to_end.py`)

Covers all 10 mandatory E2E workflows and edge cases:
1. **Health & OpenAPI Docs**: `/health`, `/docs`, `/openapi.json`.
2. **TEST 1 (OTP + Verification)**: Farmer OTP generation/expiry/wrong-attempt rejection, profile submission, non-admin 403 block, admin approval -> `is_verified=True`.
3. **TEST 2–8 (Full Circular Supply Chain)**:
   - AI Waste Scanner (`POST /api/v1/scan`) -> Tamil/English metadata, disclaimer, dev fallback disclosure, matched verified buyers.
   - Raw Material Listing creation linked to `ai_scan_id`.
   - Buyer search & district filtering, enquiry, and quotation.
   - Farmer quotation acceptance -> `RawMaterialOrder` created & `available_quantity` decremented -> `delivered` creates `InventoryLot`.
   - Manufacturer over-consumption guard (400 error) -> valid `ProductionBatch` (`BATCH-C2C-2026-NNNN`) deducts `InventoryLot`.
   - Finished product linked to `ProductionBatch`.
   - Customer search, wishlist toggle, cart add, checkout, Razorpay HMAC rejection on bad signature, valid HMAC verification, idempotent duplicate callback without double stock deduction.
   - Public QR traceability (`GET /api/v1/traceability/product/{id}` and QR PNG) without auth token and zero PII leakage.
4. **TEST 9–10 (Security & Edge Cases)**: Refresh token rotation & replay rejection (401), RBAC 403 enforcement, admin self-escalation 422 block, invalid MIME upload 400 block, empty search pagination, smart price estimator, live impact counters, and village impact board.

## Flutter Widget Tests (`mobile_app/test/widget_test.dart`)

- Tamil-first `AppStrings` default & English switching verification.
- `ThemeModeNotifier` light/dark theme toggle widget test.
