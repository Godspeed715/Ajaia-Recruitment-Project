from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app.core.config import SESSION_MAX_AGE, Settings, load_settings
from app.core.database import Base, make_engine, make_session_factory
from app.db.seed import seed_demo_users
from app.routes import auth as auth_routes
from app.routes import documents as document_routes
from app.routes import shares as share_routes
from app.routes import versions as version_routes


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build and configure the FastAPI application."""
    resolved_settings = settings if settings is not None else load_settings()
    engine = make_engine(resolved_settings.database_url)
    session_factory = make_session_factory(engine)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        Base.metadata.create_all(bind=engine)
        with session_factory() as db:
            seed_demo_users(db)
        yield
        engine.dispose()

    application = FastAPI(title="Docs Editor", lifespan=lifespan)
    application.state.settings = resolved_settings
    application.state.engine = engine
    application.state.session_factory = session_factory

    application.add_middleware(
        SessionMiddleware,
        secret_key=resolved_settings.session_secret,
        max_age=SESSION_MAX_AGE,
        same_site="lax",
        https_only=resolved_settings.is_production,
    )

    application.include_router(auth_routes.router)
    application.include_router(document_routes.router)
    application.include_router(share_routes.router)
    application.include_router(version_routes.router)

    static_dir = Path(__file__).resolve().parent.parent / "static"
    if static_dir.is_dir():
        application.mount(
            "/",
            StaticFiles(directory=str(static_dir), html=True),
            name="static",
        )

    return application


app = create_app()
