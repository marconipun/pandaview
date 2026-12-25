from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routers import (
    admin,
    analysis,
    auth,
    dashboard,
    findings,
    health,
    inspections,
    media,
    people,
    photos,
    properties,
    quotes,
    reports,
)


def create_app() -> FastAPI:
    settings = get_settings()

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        worker = None
        if settings.analysis_worker:
            from app.analysis.worker import Worker
            from app.db import SessionLocal

            worker = Worker(SessionLocal)
            worker.start()
        yield
        if worker:
            worker.stop()

    app = FastAPI(title="PandaView API", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        max_age=600,  # cache preflight checks, so chunked uploads don't send one per chunk
    )
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(admin.router)
    app.include_router(properties.router)
    app.include_router(inspections.router)
    app.include_router(dashboard.router)
    app.include_router(photos.router)
    app.include_router(media.router)
    app.include_router(analysis.router)
    app.include_router(findings.router)
    app.include_router(reports.router)
    app.include_router(quotes.router)
    app.include_router(people.router)
    return app


app = create_app()
