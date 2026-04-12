"""FastAPI application for Staffing Matcher."""

from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent.parent / ".env")

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from staffing_matcher.api.middleware import RequestLoggingMiddleware
from staffing_matcher.api.routes import router
from staffing_matcher.core.logging import configure_logging, get_logger
from staffing_matcher.core.settings import load_settings

logger = get_logger(__name__)

app = FastAPI(
    title="Staffing Matcher API",
    description="AI-powered consultant-to-opportunity matching system",
    version="0.1.0",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure request logging
app.add_middleware(RequestLoggingMiddleware)

# Include routes
app.include_router(router)


@app.get("/health")
async def health_check() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "healthy"}


@app.on_event("startup")
async def startup_event() -> None:
    """Initialize application on startup."""
    settings = load_settings()
    configure_logging(settings)
    logger.info("Starting Staffing Matcher API")
    try:
        logger.info("Configuration loaded successfully")
    except Exception as e:
        logger.error("Failed to load configuration", error=str(e), exc_info=True)
        raise


@app.on_event("shutdown")
async def shutdown_event() -> None:
    """Cleanup on shutdown."""
    logger.info("shutdown", message="Shutting down Staffing Matcher API")
