from fastapi_canon import Feature

from .infrastructure.provider import SunriseProvider
from .presentation import router

feature = Feature(name="sunrise", routers=[router], providers=[SunriseProvider])
