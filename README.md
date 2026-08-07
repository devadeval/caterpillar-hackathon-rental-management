# Smart Rental Tracking System - Backend

This is the backend for the Smart Rental Tracking System, comprising a primary Django API and a separate FastAPI ML microservice.

## Prerequisites

- Docker and Docker Compose (Recommended)
- Python 3.10+ (If running locally)

## Getting Started

### Using Docker (Recommended)

1. Boot up the entire stack (Django, FastAPI, Redis, Postgres placeholder):
   ```bash
   docker-compose up --build
   ```

2. Once the containers are running, you can access:
   - **Django API:** `http://localhost:8000/api/v1/`
   - **Swagger Docs:** `http://localhost:8000/api/docs/`
   - **FastAPI ML Microservice:** `http://localhost:8001/`

3. **Seeding the Database (Mock Data):**
   Open a new terminal and run the custom management command inside the Django container:
   ```bash
   docker-compose exec backend python manage.py seed
   ```
   This will generate admin/manager users, 10 equipment assets, and randomized usage/rental logs.

### Running Locally without Docker

If you prefer running the servers natively on your machine:

1. **Terminal 1 - Django:**
   ```bash
   cd backend
   pip install -r requirements.txt
   python manage.py migrate
   python manage.py seed
   python manage.py runserver 0.0.0.0:8000
   ```

2. **Terminal 2 - FastAPI:**
   ```bash
   cd ml_service
   pip install -r requirements.txt
   uvicorn main:app --host 0.0.0.0 --port 8001 --reload
   ```

3. **Terminal 3 - Redis:**
   You must have Redis running locally on port `6379`, or configure the `REDIS_URL` environment variable.

## Connecting the React + Vite Frontend

1. In your frontend repository, ensure the Vite dev server allows connecting to port 8000.
2. In the React app's root `.env` file, set:
   ```env
   VITE_API_BASE_URL=http://localhost:8000/api/v1
   ```
3. Use this variable in your `fetch()` or `axios` calls:
   ```javascript
   const baseUrl = import.meta.env.VITE_API_BASE_URL;
   const response = await fetch(`${baseUrl}/equipment/`);
   ```

## Authentication

All endpoints under `/api/v1/` are protected by JWT authentication (except the token generation endpoint).

1. Generate a token using the seed admin user:
   ```bash
   curl -X POST http://localhost:8000/api/v1/auth/token/ \
   -H 'Content-Type: application/json' \
   -d '{"username": "admin", "password": "adminpass"}'
   ```
2. Use the returned `access` token in your subsequent requests:
   ```bash
   curl -H 'Authorization: Bearer <your_access_token>' http://localhost:8000/api/v1/equipment/
   ```

## ML Endpoints Orchestration

The React frontend should **only** talk to the Django API (`http://localhost:8000`).
Django acts as an orchestrator and proxies heavy workloads to the FastAPI microservice.

For example, to detect anomalies:
```bash
curl -X POST http://localhost:8000/api/v1/anomalies/detect/ \
-H 'Authorization: Bearer <token>'
```
Django will gather the required database state, POST it to `http://localhost:8001/api/ml/detect-anomalies`, parse the ML severity scores, and save the resulting anomalies into the Django database for the frontend to list.

---

## Phase 2 Features (Module 5 & QR Flow)

### New Endpoints
- **Asset Dashboard (Site View):** `GET /api/v1/dashboard/site/{site_id}/` (Lightweight polling for live status)
- **Asset Dashboard (Ops View):** `GET /api/v1/dashboard/operations/` (Cross-site rollups, revenue, alert counts)
- **Usage Summaries:** `GET /api/v1/reports/usage-summary/`
- **Log Usage:** `POST /api/v1/equipment/{id}/usage-logs/` (Payload: `{"engine_hours": 5, "idle_hours": 2, "fuel_usage": 10}`)
- **Trigger Overdue Scan:** `POST /api/v1/alerts/scan-overdue/` (Payload: `{"threshold_days": 2}`)
- **View Notifications:** `GET /api/v1/notifications/`

### The Real QR Check-in/Check-out Flow
This is a fully working, end-to-end QR code implementation. It does NOT use fake payload strings.

1. **Retrieve Payload:** `GET /api/v1/equipment/{id}/qr-payload/` returns a secure, checksum-validated string like `EQX1001|S003|a3f9c2`.
2. **Display Image:** `GET /api/v1/equipment/{id}/qr-image/` returns an actual server-generated PNG.
3. **Check Out:** `POST /api/v1/equipment/{id}/check-out/` (Payload: `{"site_id": 1, "operator_id": "OP101", "expected_days": 14}`)
4. **Check In:** `POST /api/v1/equipment/{id}/check-in/` (Payload: `{"operator_id": "OP101", "condition": "Fair"}`)

#### Next.js / React Integration Notes
To build the "Scan to Check-in" page on your frontend:

1. **Render QR Codes (Optional, if not using the backend PNG):**
   ```bash
   npm install qrcode.react
   ```
   *Usage:* `<QRCode value={payload_from_backend} />`

2. **Scan QR Codes from Device Camera:**
   ```bash
   npm install html5-qrcode
   ```
   *Usage:* This library allows you to open the phone/webcam, scan the physical QR code, and parse the payload string. Once scanned, you can parse the Equipment ID out of the payload and immediately fire a `POST` request to the `/check-in/` endpoint.

### Running the Phase 2 Demo Seed
To load the exact dataset provided in the Phase 2 specification (EQX1001-1007, specific sites, and 15 synthetic records):
```bash
docker-compose exec backend python manage.py seed_demo_data
```
*(Or `python manage.py seed_demo_data` if running natively).*
