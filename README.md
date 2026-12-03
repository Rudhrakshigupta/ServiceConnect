# ServiceConnect: Local Service Provider Management & Intelligent Matching Platform

**ServiceConnect** is a full-stack, database-connected web application designed to connect residential and commercial customers with verified local service providers in Jammu. Built as a comprehensive academic major / capstone project, ServiceConnect implements secure authentication, role-based access control, service request lifecycles, booking workflows, authentic rating calculations, and a **transparent rule-based matching recommendation engine**.

---

## 1. Project Objectives

- **Eliminate Service Discovery Friction**: Make it effortless for customers in Jammu to find qualified, nearby tradespeople across standard household trades.
- **Broad Professional Categorization**: Simplify requests using standard certified categories (Electrician, Plumber, AC Technician, Carpenter, Painter, Computer Technician, Cleaning Services, Appliance Repair, Home Repair) rather than artificially fragmenting tasks.
- **Transparent Rule-Based Matching**: Provide explainable, auditable recommendation scores based on service skills, Jammu locality proximity, budget compatibility, years of experience, and verified customer ratings without black-box machine learning hype.
- **Complete Booking & Review Lifecycle**: Support end-to-end booking states (`Pending` → `Accepted` / `Rejected` → `Completed` / `Cancelled`) and restrict customer reviews strictly to verified completed bookings.
- **Provider Autonomy**: Enable service providers to set custom prices for individual services, toggle real-time availability, and view targeted customer leads in their Jammu neighborhood.

---

## 2. Technology Stack

### Frontend
- **HTML5 & Modern CSS3**: Responsive, semantic UI following a neutral palette (white, warm beige, soft blue, and dark navy accents) with Georgia font for headings.
- **Vanilla JavaScript (ES6+)**: Modular client script with Fetch API for backend communication, JWT management, modal controls, and dynamic toast feedback.
- **Zero Heavy JS Frameworks**: No React, Angular, Vue, or Tailwind CSS bloat; 100% vanilla, clean, and fast.

### Backend
- **Python 3.11+ / 3.13**: High-performance asynchronous API architecture.
- **FastAPI**: Modern, type-safe REST APIs with automatic OpenAPI/Swagger documentation.
- **SQLAlchemy 2.0 ORM**: Relational schema mapping, referential integrity, foreign key cascading, and SQL injection protection.
- **Pydantic v2 & Pydantic-Settings**: Strict input validation, data sanitization, and environment management.
- **Uvicorn**: Lightning-fast ASGI web server.

### Database & Security
- **PostgreSQL 18** (Port 5433, database name `serviceconnect`) using the official modern **`psycopg` (v3)** driver.
- **Zero-Downtime Resilience**: Seamless automatic fallback to local SQLite (`serviceconnect.db`) for immediate offline development, testing, and grading environments where PostgreSQL is not yet started.
- **Password Hashing**: State-of-the-art **Argon2** algorithm implemented via `pwdlib` and `argon2-cffi`. Never stores plain-text credentials.
- **Authentication**: Stateless signed **JWT (JSON Web Tokens)** with HTTP Bearer authentication and role-based permissions (`customer` vs `provider`).

---

## 3. System Architecture & Folder Structure

```
ServiceConnect/
├── backend/
│   ├── __init__.py
│   ├── main.py               # FastAPI application, CORS, static mounting & health checks
│   ├── config.py             # Pydantic BaseSettings & environment configuration
│   ├── database.py           # SQLAlchemy engine, session maker, resilient DB fallback
│   ├── models.py             # Relational ORM models (Users, Providers, Services, Bookings, Reviews)
│   ├── schemas.py            # Pydantic schemas for request validation and response serialization
│   ├── auth.py               # Argon2 password hashing, JWT creation/decoding, role dependencies
│   ├── requirements.txt      # Stable pinned dependencies
│   ├── .env.example          # Environment variables template
│   ├── .env                  # Active environment variables
│   └── routers/
│       ├── __init__.py
│       ├── auth.py           # Registration, login, and profile introspection
│       ├── users.py          # Profile updates and secure password changes
│       ├── providers.py      # Provider profile management & availability toggles
│       ├── services.py       # Master service catalog & provider custom pricing
│       ├── requests.py       # Customer service request creation & incoming leads
│       ├── matching.py       # Transparent rule-based provider recommendation engine
│       ├── bookings.py       # Booking lifecycle (Pending, Accepted, Rejected, Cancelled, Completed)
│       └── reviews.py        # Verified customer reviews and dynamic rating calculations
│
├── frontend/
│   ├── index.html            # Public homepage with services, process, benefits & testimonials
│   ├── login.html            # Login portal with quick-fill demo buttons
│   ├── register.html         # Customer and Service Provider registration flows
│   ├── customer.html         # Customer dashboard, request history, metrics & profile settings
│   ├── provider.html         # Provider portal, availability switch, incoming leads & bookings
│   ├── request.html          # Broad category service request submission (Jammu localities)
│   ├── matches.html          # Intelligent matching results with transparent score breakdown
│   ├── booking.html          # Direct booking confirmation
│   ├── bookings.html         # Unified booking management with status filters
│   ├── provider-profile.html # Provider profile creation & editing (prevents duplicates)
│   ├── provider-services.html# Master catalog service selection & custom price settings
│   ├── review.html           # 5-star interactive rating and written feedback submission
│   ├── css/
│   │   └── style.css         # Complete responsive design system (Georgia typography, palette)
│   └── js/
│       └── script.js         # Fetch API client, JWT auth helpers, toasts & dynamic navbar
│
├── scripts/
│   └── seed_data.py          # Idempotent database seeding script (27 providers, 3 customers, catalog)
│
├── tests/
│   ├── conftest.py           # Pytest fixtures and isolated SQLite test database
│   ├── test_auth.py          # Registration, login, duplicate email check, role auth
│   ├── test_providers.py     # Profile creation, updating, custom pricing, availability
│   ├── test_requests.py      # Customer service request validation & broad category checks
│   ├── test_matching.py      # Rule-based matching engine, score weights, zero-match test
│   ├── test_bookings.py      # Booking state transitions & cancellation authorization
│   └── test_reviews.py       # Verified completed review submission & average rating math
│
├── .gitignore
└── README.md
```

---

## 4. Database Setup & PostgreSQL Configuration

### Default Credentials
- **Engine**: PostgreSQL 18
- **Port**: `5433` (as requested)
- **Database Name**: `serviceconnect`
- **Username**: `postgres`
- **Password**: `postgres`

### 1. Create Database in PostgreSQL
Run in `psql` or pgAdmin:
```sql
CREATE DATABASE serviceconnect;
```

### 2. Configure `.env`
In `backend/.env`:
```env
PROJECT_NAME="ServiceConnect"
VERSION="1.0.0"

# PostgreSQL 18 Configuration
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=localhost
DB_PORT=5433
DB_NAME=serviceconnect

DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5433/serviceconnect

JWT_SECRET=super_secret_jwt_key_serviceconnect_production_secure_token_2026
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440
```

> **Note on Resilient Fallback**: If PostgreSQL is temporarily stopped on port 5433, the application automatically logs a notice and switches to `serviceconnect.db` (SQLite). Existing records are preserved across server restarts.

---

## 5. Installation & Setup Instructions

### 1. Navigate to Project
```bash
cd ServiceConnect
```

### 2. Set Up Virtual Environment (Optional but recommended)
```bash
python -m venv venv
# Windows:
.\venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r backend/requirements.txt
```

### 4. Seed Realistic Sample Data
ServiceConnect comes with an idempotent seeding script containing **27 providers (3 in every category)**, 3 customer accounts, 40 master catalog services, sample requests, active bookings, and customer reviews across Jammu:
```bash
python scripts/seed_data.py
```
*(To completely reset tables and reseed: `python scripts/seed_data.py --reset`)*

---

## 6. Running the Web Application

Start the FastAPI server:
```bash
python -m uvicorn backend.main:app --reload --port 8000
```

Open your browser and navigate to:
- **Web Application**: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- **Interactive Swagger API Docs**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **ReDoc API Reference**: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

---

## 7. Demo Accounts & Credentials

All demo accounts share the password: **`Demo@1234`**

| Role | Name | Email | Category / Locality | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **Customer** | Rahul Verma | `rahul.verma@example.com` | Gandhi Nagar, Jammu | Has active & completed bookings |
| **Customer** | Priya Sharma | `priya.sharma@example.com` | Trikuta Nagar, Jammu | Has completed AC service review |
| **Customer** | Amit Kumar | `amit.kumar@example.com` | Janipur, Jammu | Open plumbing request |
| **Provider** | Sunil Sharma | `sunil.electrician@example.com` | Electrician (Gandhi Nagar) | 12 yrs exp, 5.0 rating, custom services |
| **Provider** | Manzoor Ahmed | `manzoor.electrician@example.com`| Electrician (Trikuta Nagar) | 7 yrs exp, available |
| **Provider** | Rakesh Jamwal| `rakesh.plumber@example.com` | Plumber (Channi Himmat) | 10 yrs exp, 4.0 rating, sanitary expert |
| **Provider** | Mohit Gupta | `mohit.ac@example.com` | AC Technician (Gandhi Nagar) | 9 yrs exp, 5.0 rating, HVAC certified |
| **Provider** | Arun Khajuria| `arun.tech@example.com` | Computer Tech (Gandhi Nagar) | 11 yrs exp, hardware & networks |
| **Provider** | Kuldeep Bali | `kuldeep.clean@example.com` | Cleaning (Channi Himmat) | 8 yrs exp, deep cleaning specialist |
| **Provider** | Jagjeet Singh| `jagjeet.carpenter@example.com` | Carpenter (Satwari) | 14 yrs exp, modular furniture |
| **Provider** | Kewal Krishan| `kewal.painter@example.com` | Painter (Trikuta Nagar) | 15 yrs exp, Asian Paints certified |
| **Provider** | Ajay Manhas | `ajay.appliance@example.com` | Appliance Repair (Gandhi Nagar)| 13 yrs exp, washing machine & RO |
| **Provider** | Gopal Dass | `gopal.repair@example.com` | Home Repair (Shastri Nagar) | 12 yrs exp, masonry & handyman |
| **Provider** | Vikas Chib | `vikas.electrician@example.com` | Electrician (Janipur) | Marked **Unavailable** to demonstrate filter |

*(Tip: The login page includes 1-click quick fill buttons for instant testing without typing).*

---

## 8. Intelligent Rule-Based Matching Algorithm

The matching system is a transparent, auditable recommendation engine implemented in [`backend/routers/matching.py`](file:///C:/Users/HP/.gemini/antigravity/scratch/ServiceConnect/backend/routers/matching.py).

### Phase 1: Mandatory Eligibility Filters (Hard Constraints)
Before calculating any score, a provider must pass **all mandatory criteria**:
1. **Category Match**: Provider's registered trade must match requested category.
2. **Provider Availability**: `is_available == True`. Unavailable providers are strictly excluded.
3. **Budget Tolerance**: Provider's starting rate or offered service rates must not exceed `Customer Budget * 1.25`.
4. **Service Radius**: Provider covers the customer's Jammu locality.

### Phase 2: Transparent Weighted Scoring (Max 100 Points)
Eligible providers are ranked according to a multi-factor formula:

$$\text{Match Score} = S_{\text{service}} + L_{\text{location}} + B_{\text{budget}} + E_{\text{experience}} + R_{\text{rating}}$$

1. **Service Relevance (40%)**:
   - Compares problem description keywords against the provider's offered specialized services and bio.
   - Direct match with a specialized service offering awards full bonus (+15). Comprehensive catalog coverage awards (+10). Baseline (+25).
2. **Location / Proximity in Jammu (25%)**:
   - Exact locality match (e.g. both in Gandhi Nagar): **25 / 25**.
   - Same Jammu geographic zone (South, North, or Central/West): **22 / 25**.
   - Municipal Jammu coverage (within 15km standard radius): **18 / 25**.
3. **Budget Compatibility (20%)**:
   - Provider starting / service price $\le$ customer budget: **20 / 20**.
   - Within 15% flexible range: **13 / 20**.
   - Within 25% upper tolerance: **8 / 20**.
4. **Provider Experience (10%)**:
   - 10+ years experience: **10 / 10**.
   - 6–9 years: **8.5 / 10**.
   - 3–5 years: **7 / 10**.
   - 1–2 years: **5 / 10**.
5. **Verified Customer Rating (5%)**:
   - Calculated dynamically from actual reviews in PostgreSQL: $(\text{Avg Rating} / 5.0) \times 5.0$.
   - Unrated new providers receive a neutral baseline score of **3.0 / 5.0**.

Every match result returned to the frontend displays the exact numerical points scored per factor and human-readable explanation notes.

---

## 9. Automated Testing

All major workflows are backed by automated backend unit and integration tests using `pytest` and `fastapi.testclient`.

Run the full test suite:
```bash
python -m pytest tests/ -v
```

### Verified Test Suites:
- `tests/test_auth.py`: Customer & provider registration, duplicate email rejection, Argon2 password verification, role authorization.
- `tests/test_providers.py`: Profile creation, profile retrieval, profile updating (duplicate prevention), adding services, updating custom rates, removing services, availability toggles.
- `tests/test_requests.py`: Request creation, broad category validation, locality checks, request retrieval.
- `tests/test_matching.py`: Rule-based matching engine, multi-factor score breakdown, unavailable provider exclusion, zero-match budget edge cases.
- `tests/test_bookings.py`: End-to-end booking lifecycle (Pending $\rightarrow$ Accepted $\rightarrow$ Completed), customer cancellation, provider acceptance/rejection, user authorization checks.
- `tests/test_reviews.py`: Review submission on completed bookings, rejection of reviews on unfinished bookings, duplicate review prevention, dynamic average rating calculation.

---

## 10. Summary of Academic Project Deliverables

- **Frontend**: 100% responsive, semantic HTML5, modern CSS3 design system (Georgia typography, subtle card elevations, neutral palette), vanilla JavaScript Fetch API integration.
- **Backend**: FastAPI modular architecture with 8 dedicated routers, dependency injection, and Pydantic validation schemas.
- **Database**: PostgreSQL 18 with SQLAlchemy ORM, foreign keys, cascading deletes, unique constraints, and check constraints.
- **Security**: Argon2 password hashing via `pwdlib`, signed JWT bearer tokens, role-based guard rails.
- **Matching Engine**: Fully implemented rule-based recommendation system with weighted breakdown.
- **Testing**: 14 automated pytest test cases passing.
- **Demo Data**: 27 verified providers, 3 customers, 40 master catalog services, sample requests, bookings, and reviews in Jammu.
