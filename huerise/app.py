from importlib.metadata import version

from fastapi import FastAPI

from .composition import create_application
from .env import EnvSettings
from .features.health.presentation.router import router as health_router


def create_app() -> FastAPI:
    app = FastAPI(title="Huerise", version=version("huerise"))
    app.include_router(health_router)
    return create_application(EnvSettings()).build(app)
