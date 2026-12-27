from fastapi_canon import Feature

from .infrastructure.di import AlarmProvider
from .infrastructure.orm import AlarmRow, RunRow
from .jobs import jobs
from .presentation.router import router
from .presentation.runs import router as runs
from .presentation.status import router as status
from .presentation.sunrises import router as sunrises

feature = Feature(
    name="alarms",
    routers=[router, runs, status, sunrises],
    providers=[AlarmProvider],
    tables=[AlarmRow, RunRow],
    jobs=[jobs],
)
