# Crop to Cash — Setup Guide

## 1. Prerequisites

- **Backend**: Python 3.11+ (verified with Python 3.13.14)
- **Containers (recommended for PostgreSQL + MinIO)**: Docker & Docker Compose
- **Frontend**: Flutter stable SDK (3.24+ / Dart 3.4+) with Android Studio (for APK) and Chrome (for Web)

## 2. Environment Configuration

Copy `.env.example` to `.env` in the repository root and configure:
- `DATABASE_URL` (PostgreSQL via Docker Compose or SQLite local dev fallback)
- `GEMINI_API_KEY` (optional in dev; enables live Gemini Vision scanning)
- `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET` (optional in dev; enables live Razorpay test mode)

## 3. Running with Docker Compose (PostgreSQL + MinIO + FastAPI)

```bash
cd infrastructure
docker compose up --build
```

Services:
- FastAPI Backend & Swagger Docs: `http://localhost:8000/docs`
- MinIO Console: `http://localhost:9001`

## 4. Running Backend Locally (Python venv)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m alembic upgrade head
python -m scripts.seed_data
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## 5. Running Flutter Web & Android

```bash
cd mobile_app
flutter pub get
flutter gen-l10n
flutter run -d chrome --dart-define=API_BASE_URL=http://localhost:8000/api/v1
```

For Android APK release:
```bash
flutter build apk --release --dart-define=API_BASE_URL=http://10.0.2.2:8000/api/v1
```
