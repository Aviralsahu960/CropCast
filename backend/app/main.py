"""CropCast FastAPI application entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.config import get_settings
from app.database import init_db
from app.routers import advisory, auth, consent, fields, health, photos, weather


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database schema on startup."""
    init_db()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        description=(
            "CropCast API: field profiles, OpenCV photo checks, EfficientNet growth stage "
            "and lodging inference, Open-Meteo 5-day weather alerts, and explained bilingual "
            "(Hindi/English) harvest advisories."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router)
    app.include_router(auth.router, prefix=settings.api_prefix)
    app.include_router(consent.router, prefix=settings.api_prefix)
    app.include_router(fields.router, prefix=settings.api_prefix)
    app.include_router(weather.router, prefix=settings.api_prefix)
    app.include_router(photos.router, prefix=settings.api_prefix)
    app.include_router(advisory.router, prefix=settings.api_prefix)

    return app


app = create_app()
