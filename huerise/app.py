from importlib.metadata import version

from fastapi import FastAPI

from .composition import create_application


def create_app() -> FastAPI:
    return create_application().build(
        FastAPI(title="Huerise", version=version("huerise"))
    )
