"""Application factory for the AI Receptionist API.

``create_app`` builds the app without side effects. Firebase starts in the
lifespan, so building the app (for example in tests) needs no credentials.
"""

from contextlib import asynccontextmanager
from typing import AsyncIterator, Callable, Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.firebase import init_firebase
from app.core.settings import Settings, get_settings

FirebaseInitialiser = Callable[[Settings], object]


def _include_routers(app: FastAPI) -> None:
    from app.routes.analytics import router as analytics_router
    from app.routes.chat import router as chat_router
    from app.routes.projects import router as projects_router

    app.include_router(chat_router)
    app.include_router(projects_router)
    app.include_router(analytics_router)


def create_app(
    settings: Optional[Settings] = None,
    *,
    include_routers: bool = True,
    firebase_initialiser: FirebaseInitialiser = init_firebase,
) -> FastAPI:
    """Build the FastAPI app.

    Args:
        settings: app settings. Defaults to settings from the environment.
        include_routers: include the chat, projects and analytics routers.
        firebase_initialiser: called once at start-up. Tests pass a no-op.
    """
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        firebase_initialiser(settings)
        app.state.started = True
        try:
            yield
        finally:
            app.state.started = False

    app = FastAPI(
        title="AI Receptionist API",
        description="RAG-powered AI receptionist chatbot",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.settings = settings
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
