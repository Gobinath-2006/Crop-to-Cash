# Crop to Cash (கிராப் டு கேஷ்)

**Turn Every Crop into an Opportunity.**  
*ஒவ்வொரு பயிர் கழிவிலும் ஒரு புதிய வருமானம்.*

An AI-powered agricultural circular-economy marketplace for Tamil Nadu, India connecting **Farmers**, **Raw Material Buyers**, **Manufacturers**, **Finished Product Sellers**, **Customers**, and **Admins** with full farm-to-delivery QR traceability.

## Project Structure

- `backend/` — FastAPI, SQLAlchemy 2.0, Alembic migrations, PostgreSQL/SQLite, Gemini Vision `/scan`, Razorpay test verification, QR traceability, Pytest E2E suite.
- `mobile_app/` — Flutter (Android + Web) Material 3 app with Deep Paddy Green & Turmeric Gold palette, Noto Sans Tamil, `app_ta.arb` / `app_en.arb`, Riverpod, GoRouter, Dio, Secure Storage, Hive offline farmer mode.
- `infrastructure/` — `docker-compose.yml` for PostgreSQL 16, MinIO (S3), and FastAPI backend.
- `scripts/` — `backup_db.sh` and `restore_db.sh`.
- `docs/` — Schema, API, Setup, Test Plan, and Backup/Recovery documentation.

## Quick Start (Backend)

```powershell
cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m scripts.seed_data
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Swagger UI: `http://localhost:8000/docs`

## Running Tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

## Development Demo Accounts (Development Mode Only)

| Role | Phone | Notes |
| --- | --- | --- |
| Farmer | `+919840000101` | Muthukumaravel S., Pollachi (Coimbatore) |
| Raw Material Buyer | `+919840000201` | Cauvery Agro Fibres Pvt Ltd |
| Manufacturer | `+919840000301` | Pollachi Green Coir Works |
| Seller | `+919840000401` | Pasumai Eco Store |
| Customer | `+919840000501` | Priya Dharshini |
| Admin (Dev Demo) | `+919000000001` | Seeded only when `APP_ENV=development` |
