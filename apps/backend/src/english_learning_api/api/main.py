from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from english_learning_api.api.routers import health, transcripts, translate
from english_learning_api.application.application_translate import ApplicationTranslate
from english_learning_api.application.application_ytdlp import ApplicationYtdlp
from english_learning_api.share.db import get_session_factory, init_db_schema


def create_app() -> FastAPI:
    init_db_schema()
    factory = get_session_factory()
    app = FastAPI(title="english-learning-api")
    app.state.application_ytdlp = ApplicationYtdlp(session_factory=factory)
    app.state.application_translate = ApplicationTranslate(session_factory=factory)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health.router)
    app.include_router(transcripts.router)
    app.include_router(translate.router)
    return app


app = create_app()
