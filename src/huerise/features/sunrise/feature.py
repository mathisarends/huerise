from fastapi_canon import Feature

from huerise.features.sunrise.infrastructure.di import SunriseProvider
from huerise.features.sunrise.presentation.router import router

feature = Feature(name="sunrise", routers=[router], providers=[SunriseProvider])
