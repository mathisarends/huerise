from fastapi_canon import Feature

from huerise.features.alarms.infrastructure.di import AlarmProvider
from huerise.features.alarms.infrastructure.orm import AlarmRow
from huerise.features.alarms.jobs import jobs
from huerise.features.alarms.presentation.router import router

feature = Feature(
    name="alarms",
    routers=[router],
    providers=[AlarmProvider],
    tables=[AlarmRow],
    jobs=[jobs],
)
