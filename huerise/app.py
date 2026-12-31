from importlib.metadata import version

from fastapi import FastAPI

from .composition import create_application
from .env import EnvSettings


def create_app() -> FastAPI:
    return create_application(EnvSettings()).build(
        FastAPI(title="Huerise", version=version("huerise"))
    )
