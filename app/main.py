import logging
import os
from contextlib import asynccontextmanager
from time import perf_counter

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from scalar_fastapi import get_scalar_api_reference

from api.router import master_router
from app.api.router import api_v1_router
from app.core.config import settings
from app.core.exceptions import add_exception_handlers
from app.database.session import create_db_tables

logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan_handler(app: FastAPI):
    try:
        await create_db_tables()
    except Exception:
        logger.exception("Database table creation skipped or failed on startup")
    yield

app = FastAPI(
    title="ShopSphere API",
    description="""
# ShopSphere - Full-Stack E-Commerce Platform API

A production-style e-commerce backend built with **FastAPI**, **PostgreSQL**, **SQLAlchemy ORM**, **Pydantic v2**, **Redis**, and **Celery**.

### Key Architectural Modules:
- **Authentication & RBAC**: JWT access/refresh tokens with CUSTOMER, SELLER, and ADMIN role separation.
- **Product Catalog**: Hierarchical categories, variants, faceted filtering, keyword search, and pagination.
- **Shopping Cart & Wishlist**: Real-time server-side recalculated pricing (never trusting client prices).
- **Checkout & Inventory**: ACID database transactions with row-level locking (`with_for_update`) to prevent overselling race conditions.
- **Orders & Lifecycle**: Finite status state machine (`PLACED` -> `DELIVERED`), tracking timeline event audit trail, and cancellation with automatic inventory restock.
- **Payment Sandbox**: Card payment simulation with idempotency, status transitions, and failure handling.
- **Customer Reviews**: Star ratings (1-5) with verified purchaser verification.
- **Admin & Seller Dashboards**: Store statistics, platform revenue, and low-stock alerts.
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan_handler,
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5500",
        "http://127.0.0.1:5500",
        "https://udmbackend.vercel.app",
    ],
    allow_origin_regex=r"https://ecommerce-website-.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Total-Count", "X-Page", "X-Limit", "X-Total-Pages", "*"],
)

# Global Centralized Exception Handlers
add_exception_handlers(app)

# Mount ShopSphere API v1 Routers
app.include_router(api_v1_router)

# Mount legacy logistics routes for backward compatibility
app.include_router(master_router)

@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    start = perf_counter()
    response: Response = await call_next(request)
    duration = round(perf_counter() - start, 4)
    response.headers["X-Process-Time"] = str(duration)
    return response

@app.get("/", tags=["Health"])
def root():
    return {
        "status": "online",
        "name": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "docs": "/docs",
        "scalar_docs": "/scalar-docs",
    }

@app.get("/health", tags=["Health"])
def healthcheck():
    return {
        "status": "healthy",
        "environment": settings.ENVIRONMENT,
        "service": "ShopSphere API",
    }

@app.get("/scalar-docs", include_in_schema=False)
def scalar_documentation():
    return get_scalar_api_reference(
        openapi_url=app.openapi_url,
        title="ShopSphere Modern API Documentation",
    )
