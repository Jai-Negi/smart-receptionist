"""Application factory for the AI Receptionist API.

Building the app through ``create_app`` keeps import-time side effects out of
tests. Routers are imported only when ``include_routers`` is true, because
several route and service modules still create a Firestore client at import.
"""

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Run startup and shutdown work for the app."""
    app.state.started = True
    try:
        yield
    finally:
        app.state.started = False


def _include_routers(app: FastAPI) -> None:
    # Imported here so that building the app without routers never touches
    # Firebase or loads the embedding model.
    from app.routes.analytics import router as analytics_router
    from app.routes.chat import router as chat_router
    from app.routes.projects import router as projects_router

    app.include_router(chat_router)
    app.include_router(projects_router)
    app.include_router(analytics_router)


def create_app(*, include_routers: bool = True) -> FastAPI:
    """Build the FastAPI app.

    Args:
        include_routers: include the chat, projects and analytics routers.
            Tests pass False to build the app without Firebase credentials.
    """
    app = FastAPI(
        title="AI Receptionist API",
        description="RAG-powered AI receptionist chatbot",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.started = False

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,  # auth uses the Authorization header, not cookies
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    if include_routers:
        _include_routers(app)

    return app
