# TrackForge Fleet Intelligence — Architecture & Technical Reference

---

## 1. FRONTEND

### Framework & Core Libraries
- **Framework**: Next.js 16 (App Router, React 19, TypeScript).
- **Styling**: Vanilla Tailwind CSS (Custom light theme dashboard layout with `#F5C518` accent yellow and dark `#111111` sidebar).
- **Icons & Visuals**: `lucide-react`.
- **Data Visualization**: `recharts` (BarChart, LineChart, PieChart, AreaChart).
- **HTTP Client**: `axios`.

---

### Screens & Page Routes

| Route | File Path | Purpose / Description |
| :--- | :--- | :--- |
| `/` | `src/app/page.tsx` | Public Landing Page featuring Hero banner, Features overview, "How It Works" workflow, and Login CTAs. |
| `/login` | `src/app/login/page.tsx` | Authentication screen featuring role toggle (Site Manager vs Operations Manager) and JWT credential dispatch. |
| `/dashboard` | `src/app/dashboard/page.tsx` | Main authenticated workspace layout containing sidebar navigation, header, role context, and dynamic tab rendering. |

---

### Components & Views

| Component | File Path | Screen / Role | Functionality |
| :--- | :--- | :--- | :--- |
| `SiteManagerDashboard` | `components/SiteManagerDashboard.tsx` | Site Manager | Tactical dashboard: 7 metric KPI cards, active alerts feed, live RPM/Temp line chart, and ML Sync trigger button. |
| `OpsManagerDashboard` | `components/OpsManagerDashboard.tsx` | Ops Manager | Strategic overview: multi-yard cards, site utilization bars, revenue rollups, bar chart comparison, and alert density pie chart. |
| `AssetRegistry` | `components/AssetRegistry.tsx` | Both Roles | Master equipment table displaying Equipment Name, Machine Model, Machine Type, Site Location, Operating Status, LightGBM Risk Score %, and Isolation Forest Anomaly Status. |
| `AlertsView` | `components/AlertsView.tsx` | Both Roles | ML Site Alerts feed displaying priority badges (`CRITICAL`/`HIGH`), machine names, ML diagnostic reasons, recommendations, and LightGBM risk scores. |
| `ForecastView` | `components/ForecastView.tsx` | Ops Manager | Demand forecasting view with Recharts 6-month projected demand vs fleet capacity area chart and shortfall risk KPIs. |
| `RevenueAnalytics` | `components/RevenueAnalytics.tsx` | Ops Manager | Revenue analytics dashboard featuring horizontal bar charts by machine category (in ₹ Rupees and Lakhs/Crores). |
| `CheckInOutView` | `components/CheckInOutView.tsx` | Site Manager | Terminal form for dispatching/returning machinery, dynamic asset QR code generator, print tag trigger, and interactive Asset Registry Quick Selector grid. |
| `EquipmentDetailView` | `components/EquipmentDetailView.tsx` | Site Manager | Machine profile selector with location, hourly rate, LightGBM risk score, ML recommendation box, 24h engine diagnostics, runtime & fuel burn widget, and incident history. |
| `UserManagementView` | `components/UserManagementView.tsx` | Ops Manager | Employee role management table with Tamil/Indian names (`Karthik Raja`, `Anitha Sundaram`, etc.), emails, access roles, and last login timestamps. |
| `PlaceholderView` | `components/PlaceholderView.tsx` | Both Roles | Generic "Coming Soon / Locked" screen module. |

---

### Form Fields & Validation

1. **Login Form** (`src/app/login/page.tsx`):
   - `username` (`string`, text input, required)
   - `password` (`string`, password input, required)
   - `role` (`site_manager` \| `operations_manager`, button toggle)

2. **Check-In / Out Terminal Form** (`CheckInOutView.tsx`):
   - `action` (`check_out` \| `check_in`, button toggle)
   - `selectedEq` (`string`, select dropdown, required)

---

### API Client & Base URL Configuration
- **File**: `src/lib/api.ts`
- **Setup**: Axios instance configured with `baseURL: 'http://localhost:8000/api/v1'`.
- **Interceptors**: 
  - **Request**: Automatically reads `access_token` from `localStorage` and appends header `Authorization: Bearer <token>`.
  - **Response**: Listens for `401 Unauthorized` errors and automatically attempts token refresh using `refresh_token` from `localStorage`.

---

### State Management Approach
- Local component-level state via React `useState` and `useEffect`.
- Persistent session storage using browser `localStorage` for JWT access and refresh tokens.

---

## 2. BACKEND

### Backend Services & Folder Structure

```text
RENTAL SYSTEM/
├── backend/                  # Django REST Framework Service (Port 8000)
│   ├── core/                 # Settings, URLs, SimpleJWT, Swagger config
│   ├── accounts/             # User model, custom auth endpoints
│   ├── equipment/            # Dealer, Site, Equipment, EquipmentEvent models & APIs
│   ├── rentals/              # RentalAgreement, UsageLog models & APIs
│   └── analytics/            # Anomaly, Alert, ForecastResult, Notification models & APIs
└── ml_service/               # FastAPI Microservice (Port 8001)
    ├── main.py               # FastAPI application entrypoint
    ├── alerts.csv            # Equipment telemetry training dataset
    └── routers/              # ML pipeline routers (alert_engine, anomaly_detection, forecasting, record_linkage)
```

---

### Models & Entities

#### 1. Accounts App (`backend/accounts/models.py`)
- **`User`** (inherits `AbstractUser`):
  - `role` (`CharField`: `operations_manager`, `site_manager`, `admin`)
  - `site` (`ForeignKey` to `Site`, nullable)

#### 2. Equipment App (`backend/equipment/models.py`)
- **`Dealer`**: `name`, `contact_email`, `created_at`
- **`Site`**: `name`, `location`, `created_at`
- **`Equipment`**: `equipment_id` (golden ID), `equipment_type`, `serial_number`, `condition` (`Good`, `Fair`, `Needs Maintenance`, `Damaged`), `daily_rate`, `dealer` (FK), `current_site` (FK), `source_records_json`, `created_at`, `updated_at`
- **`EquipmentEvent`**: `equipment` (FK), `event_type` (`check_in`, `check_out`, `maintenance`), `site` (FK), `operator_id`, `notes`, `created_at`

#### 3. Rentals App (`backend/rentals/models.py`)
- **`RentalAgreement`**: `equipment` (FK), `site` (FK), `start_date`, `expected_end_date`, `actual_end_date`, `status` (`active`, `completed`, `overdue`), `created_at`
- **`UsageLog`**: `rental` (FK), `date`, `engine_hours`, `idle_hours`, `fuel_usage`, `operator_id`, `condition`, `created_at`

#### 4. Analytics App (`backend/analytics/models.py`)
- **`Anomaly`**: `usage_log` (FK, optional), `equipment` (FK), `score` (float 0-100), `severity` (`Critical`, `High`, `Normal`), `reason`, `recommended_action`, `is_resolved`, `created_at`
- **`Alert`**: `rental` (FK), `risk_score` (float 0-100), `priority_score` (float), `recommended_action`, `reason`, `message`, `is_resolved`, `created_at`
- **`ForecastResult`**: `site` (FK), `forecast_date`, `expected_demand` (float), `created_at`
- **`NotificationLog`**: `channel`, `recipient`, `message`, `status`, `created_at`

---

### Machine Learning & Business Logic Modules

1. **Alert Engine & Risk Classifier** (`ml_service/routers/alert_engine.py`):
   - Trains a **LightGBM Classifier** on `alerts.csv` equipment telemetry (`engine_hours`, `idle_hours`, `temperature_f`, `vibration_hz`, `hydraulic_psi`).
   - Calculates a combined risk score (%) and recommendation FSM (`immediate_repair`, `schedule_inspection`, `reassign`, `return_early`, `extend`, `monitor`).

2. **Anomaly Detection Pipeline** (`ml_service/routers/anomaly_detection.py`):
   - Runs **Isolation Forest** (multivariate outlier detection) combined with **Z-Score statistical analysis** and rule checks (e.g., zero engine hours on active rental, missing site ID).

3. **Demand Forecasting Pipeline** (`ml_service/routers/forecasting.py`):
   - Fits **Facebook Prophet** time-series models on site rental history to project 30-day equipment demand.

4. **Record Linkage & Deduplication** (`ml_service/routers/record_linkage.py`):
   - Performs record linkage routines to merge duplicate machine records into single Golden Records.

---

## 3. API LAYER

### Django REST Framework Endpoints (Port 8000)

| Method | Endpoint Path | Called By | Purpose / Function | Expected Request / Query | Response Shape |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/auth/token/` | Frontend | Login & obtain JWT tokens | `{ username, password }` | `{ access, refresh }` |
| `POST` | `/api/v1/auth/token/refresh/` | Frontend | Refresh expired JWT access token | `{ refresh }` | `{ access }` |
| `GET` | `/api/v1/auth/me/` | Frontend | Fetch logged-in user profile & role | None (Bearer token header) | `{ id, username, role, site }` |
| `GET` | `/api/v1/equipment/` | Frontend | List all equipment + ML risk scores | None | Array of equipment objects + `ml_risk_score`, `ml_anomaly_status` |
| `PATCH` | `/api/v1/equipment/{id}/` | Frontend | Update machine status (Check-In/Out) | `{ status: "active" \| "idle" }` | Updated equipment object |
| `GET` | `/api/v1/sites/` | Frontend | List construction yards & sites | None | Array of site objects |
| `GET` | `/api/v1/alerts/` | Frontend | List alerts sorted by priority | None | Array of alert objects |
| `POST` | `/api/v1/alerts/generate/` | Frontend | Trigger ML risk scoring & alert generation | None | `{ status: "success", alerts_generated: N }` |
| `POST` | `/api/v1/anomalies/detect/` | Internal/Frontend | Run Isolation Forest anomaly detection | None | `{ status: "success", anomalies_detected: N }` |
| `POST` | `/api/v1/forecasts/generate/` | Frontend | Generate 30-day Prophet demand forecast | None | `{ status: "success", data: [...] }` |
| `GET` | `/api/v1/dashboard/site/{id}/` | Frontend | Telemetry payload for Site Manager | Path param `site_id` | Array of machine status objects |
| `GET` | `/api/v1/dashboard/operations/` | Frontend | Operations Manager multi-site rollups | None | `{ equipment_by_site, revenue_by_site, active_alerts_count }` |

---

### Internal Service-to-Service Endpoints (FastAPI Port 8001)

| Method | Endpoint Path | Caller Service | Purpose | Payload Input | Response Output |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/ml/score-risk` | Django `AlertViewSet` | Compute LightGBM risk scores | `{ rentals: [...] }` | `{ alerts: [...] }` |
| `GET` | `/api/ml/dataset-alerts` | Django `AlertViewSet` | Return pre-calculated dataset ML alerts | None | `{ status: "success", alerts: [...] }` |
| `POST` | `/api/ml/detect-anomalies` | Django `AnomalyViewSet` | Run Isolation Forest & Z-score checks | `{ records: [...] }` | `{ results: [...] }` |
| `POST` | `/api/ml/forecast` | Django `ForecastViewSet` | Run Prophet demand forecasting | `{ history: [...] }` | `{ forecast: [...] }` |

---

## 4. DATABASE

- **Engine**: SQLite (`backend/db.sqlite3`).
- **ORM**: Django ORM.

### Schema & Relationships

```mermaid
erDiagram
    Dealer ||--o{ Equipment : "supplies"
    Site ||--o{ Equipment : "hosts"
    Site ||--o{ RentalAgreement : "located_at"
    Equipment ||--o{ RentalAgreement : "leased_under"
    Equipment ||--o{ EquipmentEvent : "logs_events"
    RentalAgreement ||--o{ UsageLog : "tracks_daily_usage"
    UsageLog ||--o{ Anomaly : "triggers"
    Equipment ||--o{ Anomaly : "flagged_on"
    RentalAgreement ||--o{ Alert : "generates"
    Site ||--o{ ForecastResult : "forecasted_for"
```

### Constraints & Indexes
- `Equipment.equipment_id`: `unique=True` (Golden Record ID).
- `UsageLog`: `unique_together = ('rental', 'date')`.
- `ForecastResult`: `unique_together = ('site', 'forecast_date')`.

---

## 5. TECH STACK & INTEGRATIONS

| Layer | Language / Tool | Libraries / Frameworks | Purpose |
| :--- | :--- | :--- | :--- |
| **Frontend** | TypeScript / JavaScript | Next.js 16, React 19, Tailwind CSS, Lucide React, Recharts, Axios | User Interface, Interactive Dashboards, QR Code Rendering |
| **Backend** | Python 3.12 | Django 5.x, Django REST Framework, SimpleJWT, drf-spectacular, httpx | Primary REST API, Persistence, Auth, Service Orchestration |
| **ML Microservice**| Python 3.12 | FastAPI, LightGBM, scikit-learn (Isolation Forest), Facebook Prophet, pandas, numpy, uvicorn | ML Risk Scoring, Anomaly Detection, Demand Forecasting |
| **Database** | SQL | SQLite 3 | Relational Storage |

---

## 6. OBSERVATIONS & INCONSISTENCIES FLAGGED

1. **User Management Endpoint**: The `UserManagementView.tsx` component renders mock user data for Tamil/Indian employees because DRF `DefaultRouter` does not expose a public `/api/v1/users/` endpoint (only `/api/v1/auth/me/` for the logged-in user).
2. **Hourly vs Daily Rate Property**: Frontend components reference `selectedEq.hourly_rate`, whereas the underlying Django model field is `Equipment.daily_rate`. Serializer defaults handle fallback formatting smoothly.
