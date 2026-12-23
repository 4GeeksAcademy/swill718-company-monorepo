"""FastAPI application for the Supplier Management API."""

import logging
from dotenv import load_dotenv

# Load .env / .env.local before any module reads environment variables
load_dotenv()

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import sys
from pathlib import Path

# Add API and repository roots to the import path. Domain rules are shared
# across the API and CLI consumers in the repository-level shared package.
API_ROOT = Path(__file__).resolve().parent
REPOSITORY_ROOT = API_ROOT.parents[1]
sys.path.insert(0, str(REPOSITORY_ROOT))
sys.path.insert(0, str(API_ROOT))

from seed import seed_database
from scripts.seed_incidents import seed_csv as seed_historical_incidents
from routes.suppliers import router as suppliers_router
from routes.incident_management import router as incident_management_router
from routes.auth import router as auth_router
from routes.users import router as users_router
from routes.profiles import router as profiles_router
from auth_security import get_current_user

logger = logging.getLogger("trackflow.api")

# Lifespan context manager for startup/shutdown events
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle startup and shutdown events."""
    # Startup: seed the database
    seed_database()
    try:
        inserted = seed_historical_incidents()
        logger.info("Historical incident seed complete (%d inserted)", inserted)
    except (OSError, ValueError) as exc:
        logger.error("Historical incident seed could not complete (%s)", type(exc).__name__)
    yield
    # Shutdown: nothing to do (database closes automatically)


# Create FastAPI app
app = FastAPI(
    title="TrackFlow Supplier Management API",
    description="API for managing the centralized supplier directory across USA and Spain operations",
    version="1.0.0",
    lifespan=lifespan,
)


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch unexpected request-scope failures without exposing internals."""
    logger.error("Unhandled API error (%s)", type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={"detail": "We couldn’t complete your request. Please try again or contact support."},
    )


@app.exception_handler(RequestValidationError)
async def request_validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Return validation feedback that names each problematic field."""
    field_errors = []
    for error in exc.errors():
        field = ".".join(str(loc) for loc in error.get("loc", []) if loc not in ("body", "query", "path"))
        msg = error.get("msg", "Invalid value")
        if field:
            field_errors.append(f"{field}: {msg}")
        else:
            field_errors.append(msg)
    detail = "; ".join(field_errors) if field_errors else "Some information needs attention. Please review the submitted fields and try again."
    return JSONResponse(
        status_code=422,
        content={"detail": detail},
    )

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routes
app.include_router(suppliers_router, dependencies=[Depends(get_current_user)])
app.include_router(incident_management_router)
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(profiles_router)


@app.get("/", tags=["health"])
def root():
    """Root endpoint."""
    return {
        "message": "TrackFlow Supplier Management API",
        "version": "1.0.0",
        "docs": "/docs",
        "endpoints": {
            "suppliers": "/api/suppliers",
            "filter_by_country": "/api/suppliers/filter/country?country=USA",
            "filter_by_category": "/api/suppliers/filter/category?category=carrier_last_mile",
        }
    }


@app.get("/health", tags=["health"])
def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
