"""FastAPI application for the Supplier Management API."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import sys
from pathlib import Path

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

from seed import seed_database
from routes.suppliers import router as suppliers_router

# Lifespan context manager for startup/shutdown events
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle startup and shutdown events."""
    # Startup: seed the database
    seed_database()
    yield
    # Shutdown: nothing to do (database closes automatically)


# Create FastAPI app
app = FastAPI(
    title="TrackFlow Supplier Management API",
    description="API for managing the centralized supplier directory across USA and Spain operations",
    version="1.0.0",
    lifespan=lifespan,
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
app.include_router(suppliers_router)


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
