from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from english_learning_api.api.routers import health


def create_app() -> FastAPI:
    app = FastAPI(title="english-learning-api")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health.router)
    return app


app = create_app()
