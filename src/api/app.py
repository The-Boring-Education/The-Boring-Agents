"""
FastAPI application for The Boring Agents API.

This is the main API application that handles all requests from the Admin UI.
All operations are logged comprehensively for monitoring and debugging.
"""

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.auth import API_KEY_HEADER, require_api_key
from src.api.logging_config import setup_api_logging
from src.api.middleware import RequestLoggingMiddleware
from src.api.routes import (
    aptitude_router,
    dsa_router,
    interview_prep_router,
    quiz_router,
    session_router,
)
from src.core.config import config
from src.core.env import get_env_manager


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.

    Returns:
        Configured FastAPI application instance
    """
    # Set up logging first
    setup_api_logging()

    # Get environment
    env_manager = get_env_manager()
    environment = env_manager.get("ENVIRONMENT", "dev")

    # Create FastAPI app
    app = FastAPI(
        title="The Boring Agents API",
        version="0.1.0",
        description="AI-powered content generation API for The Boring Education platform",
    )

    # The admin UI reaches this API through TBE-Web's server-side proxy, so browsers
    # only need CORS for origins explicitly listed in CORS_ALLOWED_ORIGINS.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors_origins,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["Content-Type", API_KEY_HEADER],
    )

    # Add request logging middleware
    app.add_middleware(RequestLoggingMiddleware, environment=environment)

    # Every feature route needs the service API key; health, ping and root stay open.
    protected = [Depends(require_api_key)]
    for router in (
        quiz_router,
        interview_prep_router,
        session_router,
        aptitude_router,
        dsa_router,
    ):
        app.include_router(router, prefix="/api/v1", dependencies=protected)

    # Root API endpoint
    @app.get("/api/v1")
    def api_root():
        """Root API endpoint providing documentation and available endpoints."""
        return {
            "service": "The Boring Agents API",
            "version": app.version,
            "environment": environment,
            "status": "online",
            "endpoints": {
                "health": "/api/v1/health",
                "ping": "/api/v1/ping",
                "quiz": {
                    "generate_topic": "POST /api/v1/quiz/topics",
                    "get_topics": "GET /api/v1/quiz/topics",
                    "get_session": "GET /api/v1/quiz/session/{id}",
                    "get_session_output": "GET /api/v1/quiz/session/{id}/output",
                },
                "interview": {
                    "generate_topic": "POST /api/v1/interview/generate-topic",
                    "create_sheet": "POST /api/v1/interview/sheets",
                    "get_session": "GET /api/v1/interview/session/{id}",
                    "get_session_output": "GET /api/v1/interview/session/{id}/output",
                },
                "aptitude": {
                    "generate": "POST /api/v1/aptitude/generate",
                    "generate_batch": "POST /api/v1/aptitude/generate-batch",
                    "generate_study_guide": "POST /api/v1/aptitude/generate-study-guide",
                    "upload_study_guide": "POST /api/v1/aptitude/upload-study-guide",
                    "topics": "GET /api/v1/aptitude/topics",
                    "upload": "POST /api/v1/aptitude/upload",
                },
                "dsa": {
                    "generate_topic": "POST /api/v1/dsa/topics",
                    "generate_topic_alias": "POST /api/v1/dsa/generate-topic",
                    "sessions": "GET /api/v1/dsa/sessions",
                    "session_output": "GET /api/v1/dsa/sessions/{id}/output",
                    "push_session": "POST /api/v1/dsa/sessions/{id}/push",
                },
            },
            "docs": "/docs",
        }

    # Health check endpoint
    @app.get("/api/v1/health")
    def health():
        """Health check endpoint for monitoring."""
        return {
            "ok": True,
            "service": "The Boring Agents API",
            "version": app.version,
            "environment": environment,
        }

    # Ping endpoint
    @app.get("/api/v1/ping")
    def ping():
        """Ping endpoint (alias for health check)."""
        return {
            "ok": True,
            "service": "The Boring Agents API",
            "version": app.version,
            "environment": environment,
        }

    return app


app = create_app()
