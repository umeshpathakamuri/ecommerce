# 🚀 FastShip Delivery Management System

[![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React_19-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)](https://reactjs.org/)
[![Vite](https://img.shields.io/badge/Vite-646CFF?style=for-the-badge&logo=vite&logoColor=white)](https://vitejs.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-007ACC?style=for-the-badge&logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-316192?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS_v4-38B2AC?style=for-the-badge&logo=tailwind-css&logoColor=white)](https://tailwindcss.com/)

An end-to-end modern logistics and shipment tracking platform built for high efficiency, reliability, and real-time tracking. **FastShip** connects sellers, logistics administrators, and delivery agents on a single unified platform.

---

## 🌟 Key Features

### 📦 For Sellers
- **Shipment Creation**: Submit new parcel orders with origin, destination, weight, dimensions, and receiver details.
- **Shipment Management**: Track active, delivered, and pending shipments in real time.
- **Analytics & History**: Comprehensive dashboard to monitor delivery performance.

### 🚚 For Delivery Partners
- **Assigned Deliveries**: Access assigned shipments and delivery route details.
- **Status Updates**: Update shipment status (e.g., *Picked Up*, *In Transit*, *Out for Delivery*, *Delivered*, *Failed Delivery*).
- **QR Code Reader**: Integrated mobile-friendly QR scanner for fast status updates on the go.

### 🛠️ For Administrators
- **User Management**: Manage sellers, delivery drivers, and administrative roles.
- **System Overview**: High-level telemetry, shipment statistics, and failure resolution workflows.
- **Audit & Review**: Review flagged or failed shipment attempts.

### 🔍 Public Features
- **Instant Package Tracking**: Real-time tracking portal available for buyers and receivers without requiring login.

---

## 🛠️ Architecture & Tech Stack

```
                     ┌──────────────────────────┐
                     │   React + Vite Frontend  │
                     │  (TypeScript + Tailwind) │
                     └────────────┬─────────────┘
                                  │ REST API / JSON
                                  ▼
                     ┌──────────────────────────┐
                     │     FastAPI Backend      │
                     └────────────┬─────────────┘
                                  │
                          ┌───────▼────────┐
                          │ PostgreSQL DB  │
                          │  (SQLAlchemy)  │
                          └────────────────┘
```

| Domain | Technology |
| :--- | :--- |
| **Backend Framework** | [FastAPI](https://fastapi.tiangolo.com/) (Python 3.11+) |
| **Database & ORM** | PostgreSQL 15, [SQLAlchemy](https://www.sqlalchemy.org/) & [SQLModel](https://sqlmodel.tiangolo.com/) |
| **Frontend Framework** | [React 19](https://react.dev/) + [Vite 8](https://vitejs.dev/) |
| **Language & Styling** | TypeScript, [Tailwind CSS v4](https://tailwindcss.com/), Radix UI |
| **State & Data Fetching**| TanStack Query (React Query v5), Axios |
| **Containerization** | Docker & Docker Compose |

---

## 📁 Repository Structure

```
udmbackend/
├── api/                   # API routes, dependencies, and Pydantic schemas
│   ├── routers/           # Endpoint handlers (admin, seller, delivery_partner, shipment)
│   ├── dependencies.py    # Authentication & DB session dependencies
│   └── schemas/           # Data models & validation
├── app/                   # Core application setup & background worker
│   ├── config.py          # Environment settings
│   ├── database.py        # Database engine & session management
│   ├── main.py            # FastAPI initialization & middleware
│   └── worker/            # Celery task definitions
├── core/                  # Security, hashing, and token utilities
├── services/              # Business logic & external service integrations
├── templates/             # Jinja2 HTML templates (email & public pages)
├── tests/                 # Pytest test suite for API & models
├── frontend/              # React 19 + Vite + TypeScript web application
│   ├── src/
│   │   ├── components/    # Reusable UI components
│   │   ├── pages/         # Application views & pages
│   │   ├── api/           # Axios client & queries
│   │   └── context/       # Auth & Theme Context providers
│   ├── package.json
│   └── vite.config.ts
├── compose.yaml           # Docker Compose orchestrator
├── Dockerfile             # Backend container setup
└── requirements.txt       # Python dependencies
```

---

## 🚀 Getting Started

### Prerequisites

Ensure you have the following installed on your machine:
- **Docker** and **Docker Compose**
- *Or for manual setup:* **Python 3.11+**, **Node.js 20+**, **PostgreSQL**, and **Redis**

---

### Option 1: Quickstart with Docker Compose (Recommended)

1. **Clone the Repository**
   ```bash
   git clone https://github.com/your-username/udmbackend.git
   cd udmbackend
   ```

2. **Configure Environment Variables**
   Create a `.env` file in the root directory:
   ```bash
   cp .env.local .env
   ```

3. **Build and Run Containers**
   ```bash
   docker compose up --build
   ```
   The backend API will be live at `http://localhost:8000`.

---

### Option 2: Manual Local Setup

#### 1. Backend Setup

```bash
# Create and activate a Python virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run database migrations / seed initial data (optional)
python seed_fresh.py

# Start the FastAPI server
fastapi dev app/main.py --port 8000
```

#### 2. Celery Worker Setup (for background tasks)

```bash
celery -A app.worker.tasks worker --loglevel=info
```

#### 3. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start Vite dev server
npm run dev
```
The frontend will be live at `http://localhost:5173`.

---

## 🧪 Testing & API Documentation

### Interactive API Docs
Once the backend is running, explore and test the interactive API documentation at:
- **Scalar API Docs**: `http://localhost:8000/docs`
- **OpenAPI Schema**: `http://localhost:8000/openapi.json`

### Running Backend Tests
```bash
pytest
```

---

## 📝 Environment Variables

Key environment variables used in `.env`:

| Variable | Description | Default / Example |
| :--- | :--- | :--- |
| `DATABASE_URL` | PostgreSQL Connection String | `postgresql+psycopg://postgres:strong@localhost:5433/fastship` |
| `REDIS_HOST` | Redis Server Host | `localhost` |
| `SECRET_KEY` | JWT Secret Key | *your-secret-key* |
| `ALGORITHM` | JWT Signing Algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Session Duration | `10080` |

---

## 📄 License

Distributed under the MIT License. See `LICENSE` for more information.
