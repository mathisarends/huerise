from fastapi_canon import Background, Inject, Scoped

from huerise.features.alarms.application.scheduler import ClaimDue, Dispatch, Occurrence

jobs = Background()


async def claim(due: Inject[Scoped[ClaimDue]]) -> Occurrence | None:
    # Commit the claim before the first light command, even when the bridge fails.
    return await due()


@jobs.consume(claim, poll_seconds=1)
async def run_alarm(occurrence: Occurrence, dispatch: Inject[Dispatch]) -> None:
    await dispatch(occurrence)
