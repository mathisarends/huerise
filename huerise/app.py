from fastapi import FastAPI
from fastapi_canon import Composition, ErrorOptions, Feature

from huerise import __version__
from huerise.composition import FEATURES
from huerise.platform.feature import platform_feature


def create_app(*extra_features: Feature) -> FastAPI:
    app = FastAPI(
        title="Huerise Daylight Alarm API",
        version=__version__,
        description="Run one YAML-configured Philips Hue daylight alarm.",
    )
    composition = Composition(
        features=[platform_feature, *FEATURES, *extra_features],
        errors=ErrorOptions(type_base="urn:huerise:problem"),
    )
    return composition.build(app)


app = create_app()
