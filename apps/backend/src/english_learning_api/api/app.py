from __future__ import annotations

import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from english_learning_api.api.helpers.exception_handler import register_exception_handlers
from english_learning_api.api.routers.v1 import (
    health_router,
    transcripts_router,
    translate_router,
    voice_router,
    xray_router,
)
from english_learning_api.infra.audio.retention_job import purge_expired_audio
from english_learning_api.infra.db import get_session_factory, init_db_schema
from english_learning_api.shared.settings.load import load_settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


def create_app() -> FastAPI:
    init_db_schema()
    settings = load_settings()
    factory = get_session_factory()

    from english_learning_api.shared.dependencies import (
        get_audio_store,
        get_translate_application,
        get_voice_application,
        get_xray_application,
        get_ytdlp_application,
    )

    app = FastAPI(title="english-learning-api", lifespan=lifespan)
    app.state.application_ytdlp = get_ytdlp_application(settings)
    app.state.application_translate = get_translate_application(settings)
    app.state.application_voice = get_voice_application(settings)
    app.state.application_xray = get_xray_application(settings)
    app.state.audio_store = get_audio_store(settings)
    purge_expired_audio(app.state.audio_store.root_dir, app.state.audio_store.retention_days)
    app.state.active_session_id = None
    app.state.session_guard = threading.Lock()

    register_exception_handlers(app)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health_router.router)
    app.include_router(transcripts_router.router)
    app.include_router(translate_router.router)
    app.include_router(voice_router.router)
    app.include_router(xray_router.router)
    return app


app = create_app()
