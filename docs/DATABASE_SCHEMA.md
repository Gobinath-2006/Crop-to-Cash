# Crop to Cash — Database Schema & Relationships

Engine: PostgreSQL 16 (production / Docker Compose) with SQLite local development fallback.
All primary keys are UUIDs. Monetary fields use `NUMERIC(12, 2)`. Timestamps are stored in UTC.

## Core Relationship Diagram

```mermaid
erDiagram
    users ||--o| user_profiles : has
    users ||--o{ verification_documents : submits
    users ||--o{ ai_scans : performs
    users ||--o{ raw_material_listings : lists
    material_categories ||--o{ raw_material_listings : categorizes
    raw_material_listings ||--o{ listing_images : has
    raw_material_listings ||--o{ enquiries : receives
    raw_material_listings ||--o{ quotations : receives
    quotations ||--o| raw_material_orders : converts_to
    raw_material_orders ||--o{ inventory_lots : creates
    production_batches ||--o{ batch_material_consumption : consumes
    inventory_lots ||--o{ batch_material_consumption : used_in
    production_batches ||--o{ finished_products : produces
    finished_products ||--o{ product_images : has
    users ||--o| carts : owns
    carts ||--o{ cart_items : contains
    finished_products ||--o{ cart_items : referenced_by
    users ||--o{ wishlists : saves
    users ||--o{ customer_orders : places
    customer_orders ||--o{ customer_order_items : contains
    customer_orders ||--o{ payments : paid_via
    production_batches ||--o{ product_traceability_events : logs
    users ||--o{ notifications : receives
    users ||--o{ audit_logs : triggers
```

## Table Summary (24 Core Tables + 2 Auth Support Tables)

1. `users` – Phone, role (`farmer`, `raw_material_buyer`, `manufacturer`, `seller`, `customer`, `admin`), verification & soft-delete flags.
2. `user_profiles` – Tamil Nadu village/district, business details, GST, farm size, main crops, `verification_status`, preferred language (`ta`/`en`).
3. `verification_documents` – Uploaded KYC/farm/business docs with admin review metadata.
4. `material_categories` – 8 supported Tamil Nadu agri-waste categories with Tamil/English names & indicative price ranges.
5. `ai_scans` – Gemini Vision scan records, confidence, structured JSON, and `is_demo_fallback` flag.
6. `raw_material_listings` – Farmer listings with `quantity`, `available_quantity`, `expected_price`, `quality`, `district`, and status constraints.
7. `listing_images` – Compressed image and thumbnail keys.
8. `enquiries` – Buyer-to-farmer listing inquiries.
9. `quotations` – Buyer quotations with expiry and status (`pending`, `accepted`, `rejected`).
10. `raw_material_orders` – Created automatically when a farmer accepts a quotation; triggers `inventory_lots` on `delivered`.
11. `inventory_lots` – Manufacturer raw-material lots with `initial_quantity` and `available_quantity` check constraints.
12. `production_batches` – Unique `BATCH-C2C-YYYY-NNNN` records.
13. `batch_material_consumption` – Links batches to multiple source `inventory_lots` without exceeding available stock.
14. `finished_products` – Eco-friendly products linked to `batch_id`, `manufacturer_id`, and `seller_id`.
15. `product_images` – Product image & thumbnail keys.
16. `carts` / `cart_items` – Customer shopping cart with unique `(cart_id, product_id)`.
17. `wishlists` – Customer saved products.
18. `customer_orders` / `customer_order_items` – Orders with snapshot unit price and `batch_id` for traceability.
19. `payments` – Razorpay order/payment IDs, HMAC verification state, and webhook payload.
20. `product_traceability_events` – Farm-to-delivery events without private PII.
21. `notifications` – In-app user notifications.
22. `audit_logs` – Security and state-transition audit trail.
23. `otp_challenges` & `refresh_tokens` – Rate-limited OTP challenges and rotated refresh token hashes.
