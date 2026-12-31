from fastapi_canon import Background, Inject, Scoped, ref

from huerise.clock import Clock
from huerise.env import EnvSettings
from huerise.features.alarms.application import ClaimDue, Dispatch, Heartbeat, RunAccess
from huerise.features.alarms.domain import RunId
from huerise.features.sunrise.application import Bridge

settings = ref(EnvSettings)
background = Background()


async def _claim(
    claims: Inject[Scoped[ClaimDue]], heartbeat: Inject[Heartbeat], clock: Inject[Clock]
) -> RunId | None:
    async with claims.open() as claim_due:
        run_id = await claim_due()
    heartbeat.last_poll = clock()
    return run_id


@background.consume(_claim, poll_seconds=settings.poll_seconds)
async def run_alarm(run_id: RunId, dispatch: Inject[Dispatch]) -> None:
    await dispatch(run_id)


@background.listener()
async def watch_lights(
    bridge: Inject[Bridge], access: Inject[RunAccess], clock: Inject[Clock]
) -> None:
    async for light_id in bridge.changes():
        await access.recheck(light_id, clock())
