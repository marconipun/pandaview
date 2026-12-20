from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routers import auth, dashboard, health, inspections, media, photos, properties


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="PandaView API", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        max_age=600,  # cache preflight checks, so chunked uploads don't send one per chunk
    )
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(properties.router)
    app.include_router(inspections.router)
    app.include_router(dashboard.router)
    app.include_router(photos.router)
    app.include_router(media.router)
    return app


app = create_app()
