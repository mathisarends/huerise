from fastapi_canon import Feature

from .infrastructure.di import AlarmProvider
from .infrastructure.orm import AlarmRow
from .jobs import jobs
from .presentation.router import router

feature = Feature(
    name="alarms",
    routers=[router],
    providers=[AlarmProvider],
    tables=[AlarmRow],
    jobs=[jobs],
)
