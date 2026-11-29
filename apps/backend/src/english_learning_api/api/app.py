from __future__ import annotations

import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from english_learning_api.api.helpers.exception_handler import register_exception_handlers
from english_learning_api.api.routers.v1 import (
    auth_router,
    courses_ingestion_router,
    health_router,
    local_auth_router,
    livekit_router,
    review_router,
    shadowing_library_router,
    transcripts_router,
    translate_router,
    vocabulary_catalog_router,
    voice_router,
    xray_router,
)
from english_learning_api.infra.audio.retention_job import purge_expired_audio
from english_learning_api.infra.db import init_db_schema
from english_learning_api.shared.dependencies import get_container
from english_learning_api.shared.settings.load import load_settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    worker_loop = getattr(app.state, 'courses_worker_loop', None)
    if worker_loop is not None:
        worker_loop.start()
    try:
        yield
    finally:
        if worker_loop is not None:
            worker_loop.stop()


def create_app() -> FastAPI:
    init_db_schema()
    settings = load_settings()
    container = get_container(settings)

    app = FastAPI(title="english-learning-api", lifespan=lifespan)
    app.state.application_ytdlp = container.ytdlp_application
    app.state.application_translate = container.translate_application
    app.state.application_vocabulary_catalog = container.vocabulary_catalog_application
    app.state.application_voice = container.voice_application
    app.state.application_xray = container.xray_application
    app.state.identity_application = container.identity_application
    app.state.local_account_application = container.local_account_application
    app.state.review_application = container.review_application
    app.state.shadowing_library_application = container.shadowing_library_application
    app.state.courses_ingestion_store = container.courses_ingestion_store
    app.state.courses_ingestion_application = container.courses_ingestion_application
    app.state.courses_ingestion_worker = container.courses_ingestion_worker
    app.state.audio_store = container.audio_store
    purge_expired_audio(app.state.audio_store.root_dir, app.state.audio_store.retention_days)
    # Issue #87: a single lease has an opaque per-tab owner capability instead
    # of an unowned process-global slot. No reset endpoint is exposed.
    app.state.active_session_id = None
    app.state.active_session_account = None
    app.state.active_session_owner = ""
    # Memory-only per-document lease: never persisted in browser storage.
    app.state.active_session_doc_lease = ""
    app.state.active_session_briefing = None
    app.state.active_session_last_seen = 0.0
    app.state.ended_voice_sessions = {}
    app.state.session_guard = threading.Lock()

    register_exception_handlers(app)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health_router.router)
    app.include_router(auth_router.router)
    if settings.identity.local_enabled:
        app.include_router(local_auth_router.router)
    app.include_router(livekit_router.router)
    app.include_router(transcripts_router.router)
    app.include_router(translate_router.router)
    if settings.vocabulary_catalog.enabled:
        app.include_router(vocabulary_catalog_router.router)
    if settings.review.enabled:
        app.include_router(review_router.router)
    # Default-off: no route and no worker thread until explicitly enabled.
    if settings.courses.enabled:
        app.include_router(courses_ingestion_router.router)
        app.state.courses_worker_loop = container.courses_worker_loop
    else:
        app.state.courses_worker_loop = None
    # Auth-guarded at the route level; identity-off deployments get 401 and the
    # public Shadowing/catalog behavior is unchanged.
    app.include_router(shadowing_library_router.router)
    app.include_router(voice_router.router)
    app.include_router(xray_router.router)
    return app


app = create_app()
