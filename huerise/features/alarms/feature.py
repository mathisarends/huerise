from fastapi_canon import Feature
from fastapi_canon.integrations.database import Tables

from .infrastructure.models import AlarmRow, RunRow
from .infrastructure.provider import AlarmProvider
from .presentation.routers.alarms import router as alarms
from .presentation.routers.runs import router as runs
from .presentation.routers.status import router as status
from .presentation.routers.sunrises import router as sunrises

feature = Feature(
    name="alarms",
    routers=[alarms, runs, status, sunrises],
    providers=[AlarmProvider],
    integrations=[Tables(AlarmRow, RunRow)],
)
