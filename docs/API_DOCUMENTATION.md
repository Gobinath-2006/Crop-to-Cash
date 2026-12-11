# Crop to Cash — API Documentation

Base URL: `/api/v1`  
Interactive Swagger UI: `http://localhost:8000/docs`  
OpenAPI JSON: `http://localhost:8000/openapi.json`

## Endpoint Groups

- **Auth (`/api/v1/auth`)**: `POST /request-otp`, `POST /verify-otp`, `POST /demo-login` (dev only), `GET /demo-accounts`, `POST /refresh`, `POST /logout`, `POST /bootstrap-admin`.
- **Users & Profiles (`/api/v1/users`, `/api/v1/profiles`)**: `GET /users/me`, `POST /users/me/role`, `GET /profiles/me`, `PUT /profiles/me`.
- **Verifications (`/api/v1/verifications`)**: `POST /documents`, `GET /my`, `GET /pending` (admin), `POST /{user_id}/review` (admin).
- **Categories & Estimator (`/api/v1/categories`)**: `GET /`, `GET /price-estimate`.
- **AI Waste Scanner (`/api/v1/scan`)**: `POST /` (multipart image upload -> Gemini Vision or clearly labelled dev fallback + verified DB buyer matching).
- **Raw Material Marketplace (`/api/v1/listings`)**: `GET /` (paginated, search, district, category, price, verified filter), `GET /my`, `GET /{id}`, `POST /`, `POST /{id}/images`, `PUT /{id}`, `DELETE /{id}`.
- **Enquiries & Quotations (`/api/v1/enquiries`, `/api/v1/quotations`, `/api/v1/raw-orders`)**: `POST /enquiries`, `GET /enquiries`, `POST /quotations`, `GET /quotations`, `POST /quotations/{id}/accept`, `POST /quotations/{id}/reject`, `GET /raw-orders`, `PATCH /raw-orders/{id}/status`.
- **Manufacturing & Products (`/api/v1/inventory`, `/api/v1/batches`, `/api/v1/products`)**: `GET /inventory`, `GET /batches`, `POST /batches`, `GET /products`, `GET /products/{id}`, `POST /products`, `PUT /products/{id}`.
- **Commerce & Payments (`/api/v1/cart`, `/api/v1/wishlist`, `/api/v1/checkout`, `/api/v1/payments`)**: Cart item CRUD, wishlist toggle, `POST /checkout`, `GET /checkout/orders`, `POST /payments/verify`, `POST /payments/webhook`.
- **Public Traceability (`/api/v1/traceability`)**: `GET /product/{product_id}`, `GET /batch/{batch_number}`, `GET /batch/{batch_number}/qr`.
- **Admin & Analytics (`/api/v1/notifications`, `/api/v1/admin`, `/api/v1/analytics`)**: `GET /analytics/impact`, `GET /analytics/village-impact`, `GET /analytics/dashboard`, `GET /admin/overview`, `GET /admin/users`, `GET /admin/ai-scans`, `GET /admin/audit-logs`, `GET /admin/reports/orders.csv`.
