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
from english_learning_api.application.application_translate import ApplicationTranslate
from english_learning_api.application.application_voice import ApplicationVoice
from english_learning_api.application.application_xray import ApplicationXray
from english_learning_api.application.application_ytdlp import ApplicationYtdlp
from english_learning_api.domain.voice import ContextWindow
from english_learning_api.infra.audio.audio_store import AudioStore
from english_learning_api.infra.audio.retention_job import purge_expired_audio
from english_learning_api.infra.db import get_session_factory, init_db_schema
from english_learning_api.shared.settings.load import load_settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db_schema()
    factory = get_session_factory()
    settings = load_settings()
    voice_cfg = settings.get("voice", {}) or {}
    llm_cfg = voice_cfg.get("llm", {}) or {}
    tts_cfg = voice_cfg.get("tts", {}) or {}

    llm = None
    tts = None
    try:
        from english_learning_api.infra.llm.llm_http import HttpLlm
        from english_learning_api.infra.tts.tts_http import HttpTts

        if llm_cfg.get("base_url"):
            llm = HttpLlm(
                base_url=llm_cfg.get("base_url", ""),
                api_key=llm_cfg.get("api_key", "") or "",
                model=llm_cfg.get("model", "") or "",
            )
        if tts_cfg.get("base_url"):
            tts = HttpTts(
                base_url=tts_cfg.get("base_url", ""),
                api_key=tts_cfg.get("api_key", "") or "",
                default_voice=tts_cfg.get("voice", "alloy") or "alloy",
            )
    except Exception:  # pragma: no cover - defensive
        llm = None
        tts = None

    if not hasattr(app.state, "application_ytdlp"):
        app.state.application_ytdlp = ApplicationYtdlp(session_factory=factory)
    if not hasattr(app.state, "application_translate"):
        app.state.application_translate = ApplicationTranslate(session_factory=factory)
    if not hasattr(app.state, "application_voice"):
        app.state.application_voice = ApplicationVoice(
            session_factory=factory, llm=llm, tts=tts, context=ContextWindow
        )
    if not hasattr(app.state, "application_xray"):
        app.state.application_xray = ApplicationXray(session_factory=factory)
    if not hasattr(app.state, "audio_store"):
        app.state.audio_store = AudioStore(root_dir=Path("./audio_store"), retention_days=7)
        purge_expired_audio(app.state.audio_store.root_dir, app.state.audio_store.retention_days)
    if not hasattr(app.state, "active_session_id"):
        app.state.active_session_id = None
    if not hasattr(app.state, "session_guard"):
        app.state.session_guard = threading.Lock()

    yield


def create_app() -> FastAPI:
    init_db_schema()
    factory = get_session_factory()
    settings = load_settings()
    voice_cfg = settings.get("voice", {}) or {}
    llm_cfg = voice_cfg.get("llm", {}) or {}
    tts_cfg = voice_cfg.get("tts", {}) or {}

    llm = None
    tts = None
    try:
        from english_learning_api.infra.llm.llm_http import HttpLlm
        from english_learning_api.infra.tts.tts_http import HttpTts

        if llm_cfg.get("base_url"):
            llm = HttpLlm(
                base_url=llm_cfg.get("base_url", ""),
                api_key=llm_cfg.get("api_key", "") or "",
                model=llm_cfg.get("model", "") or "",
            )
        if tts_cfg.get("base_url"):
            tts = HttpTts(
                base_url=tts_cfg.get("base_url", ""),
                api_key=tts_cfg.get("api_key", "") or "",
                default_voice=tts_cfg.get("voice", "alloy") or "alloy",
            )
    except Exception:  # pragma: no cover - defensive
        llm = None
        tts = None

    app = FastAPI(title="english-learning-api", lifespan=lifespan)
    app.state.application_ytdlp = ApplicationYtdlp(session_factory=factory)
    app.state.application_translate = ApplicationTranslate(session_factory=factory)
    app.state.application_voice = ApplicationVoice(
        session_factory=factory, llm=llm, tts=tts, context=ContextWindow
    )
    app.state.application_xray = ApplicationXray(session_factory=factory)
    app.state.audio_store = AudioStore(root_dir=Path("./audio_store"), retention_days=7)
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