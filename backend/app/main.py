from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routers import auth, dashboard, health, inspections, photos, properties


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="PandaView API", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(properties.router)
    app.include_router(inspections.router)
    app.include_router(dashboard.router)
    app.include_router(photos.router)
    return app


app = create_app()
