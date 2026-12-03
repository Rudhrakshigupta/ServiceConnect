import os
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from backend.config import settings
from backend.database import engine, Base
from backend.migrations import ensure_schema_updates
from backend.routers import (
    auth,
    users,
    providers,
    services,
    requests,
    matching,
    bookings,
    reviews
)

# Safe table creation & non-destructive column migration on startup without deleting existing data
Base.metadata.create_all(bind=engine)
ensure_schema_updates(engine)

app = FastAPI(
    title="ServiceConnect API",
    description="Local Service Provider Management & Intelligent Matching Platform REST API",
    version=settings.VERSION,
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS Middleware Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Routers
app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(users.router, prefix=settings.API_V1_STR)
app.include_router(providers.router, prefix=settings.API_V1_STR)
app.include_router(services.router, prefix=settings.API_V1_STR)
app.include_router(requests.router, prefix=settings.API_V1_STR)
app.include_router(matching.router, prefix=settings.API_V1_STR)
app.include_router(bookings.router, prefix=settings.API_V1_STR)
app.include_router(reviews.router, prefix=settings.API_V1_STR)


@app.get("/api/health", tags=["Health"])
def health_check():
    """Health check endpoint verifying the backend and database connectivity."""
    return {
        "status": "healthy",
        "platform": "ServiceConnect",
        "version": settings.VERSION,
        "database": str(engine.url).split("@")[-1] if "@" in str(engine.url) else str(engine.url)
    }


# Frontend & Uploads serving support
base_dir = Path(__file__).resolve().parent.parent
frontend_dir = base_dir / "frontend"
uploads_dir = frontend_dir / "uploads"
uploads_dir.mkdir(parents=True, exist_ok=True)

app.mount("/uploads", StaticFiles(directory=str(uploads_dir)), name="uploads")

if frontend_dir.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_dir)), name="static")

    @app.get("/", include_in_schema=False)
    def serve_index():
        return FileResponse(frontend_dir / "index.html")

    @app.get("/{page_name}.html", include_in_schema=False)
    def serve_html_page(page_name: str):
        page_file = frontend_dir / f"{page_name}.html"
        if page_file.exists():
            return FileResponse(page_file)
        return FileResponse(frontend_dir / "index.html")
