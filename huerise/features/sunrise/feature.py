from fastapi_canon import Feature

from .infrastructure.di import SunriseProvider
from .presentation import router

feature = Feature(name="sunrise", routers=[router], providers=[SunriseProvider])
