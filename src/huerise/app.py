from importlib.metadata import version
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from huerise.composition import create_composition
from huerise.env import EnvSettings
from huerise.features.health.router import router as health_router

WEB = Path(__file__).parent / "web"


async def dashboard() -> FileResponse:
    return FileResponse(
        WEB / "index.html",
        headers={
            "Content-Security-Policy": "default-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'",
        },
    )


def create_app() -> FastAPI:
    app = FastAPI(title="Huerise", version=version("huerise"))
    app.include_router(health_router)
    app.mount("/assets", StaticFiles(directory=WEB / "assets"), name="assets")
    app.add_api_route("/", dashboard, methods=["GET"], include_in_schema=False)
    return create_composition(EnvSettings()).build(app)
