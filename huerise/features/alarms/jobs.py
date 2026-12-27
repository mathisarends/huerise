from fastapi_canon import Background, Inject, Scoped

from .application import ClaimDue, Dispatch, Occurrence

jobs = Background()


async def _claim(due: Inject[Scoped[ClaimDue]]) -> Occurrence | None:
    return await due()


@jobs.consume(_claim, poll_seconds=1)
async def run_alarm(occurrence: Occurrence, dispatch: Inject[Dispatch]) -> None:
    await dispatch(occurrence)
