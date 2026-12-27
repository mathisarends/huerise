from importlib.metadata import version

from fastapi import FastAPI

from huerise.composition import create_composition
from huerise.env import EnvSettings
from huerise.features.health.router import router as health_router


def create_app() -> FastAPI:
    app = FastAPI(title="Huerise", version=version("huerise"))
    app.include_router(health_router)
    return create_composition(EnvSettings()).build(app)
