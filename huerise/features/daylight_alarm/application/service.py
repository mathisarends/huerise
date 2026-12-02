import asyncio
import logging
from collections.abc import Awaitable, Callable
from contextlib import suppress
from dataclasses import dataclass
from typing import Literal
from uuid import UUID, uuid4

from huerise.features.lighting.domain import (
    HueClient,
    HueClientFactory,
    HueCredentialsSource,
    HueUnavailableError,
    LightingOverrideError,
    SceneNotFoundError,
)
from huerise.platform.configuration import ConfigurationSource

from .configuration import (
    ResolvedAlarm,
    SceneDoesNotBelongToRoomError,
    resolve_profile,
    select_profile,
)

logger = logging.getLogger(__name__)
START_BRIGHTNESS = 1.0

type Sleep = Callable[[float], Awaitable[None]]


class AlarmAlreadyRunningError(Exception):
    pass


class RunNotFoundError(Exception):
    pass


class RequestConflictError(Exception):
    pass


type RunState = Literal["running", "completed", "stopped", "overridden", "failed"]


@dataclass
class AlarmRun:
    run_id: UUID
    duration_seconds: int
    state: RunState = "running"


class DaylightAlarm:
    def __init__(
        self,
        configuration: ConfigurationSource,
        credentials: HueCredentialsSource,
        clients: HueClientFactory,
        *,
        step_interval: float = 1.0,
        sleep: Sleep = asyncio.sleep,
    ) -> None:
        self._configuration = configuration
        self._credentials = credentials
        self._clients = clients
        self._step_interval = step_interval
        self._sleep = sleep
        self._task: asyncio.Task[None] | None = None
        self._runs: dict[UUID, AlarmRun] = {}
        self._requests: dict[UUID, tuple[str | None, int | None]] = {}
        self._lock = asyncio.Lock()

    @property
    def is_running(self) -> bool:
        return self._task is not None and not self._task.done()

    def get_run(self, run_id: UUID) -> AlarmRun:
        try:
            return self._runs[run_id]
        except KeyError as error:
            raise RunNotFoundError(f"Unknown run: {run_id}") from error

    async def start(
        self,
        *,
        duration_seconds: int | None = None,
        profile: str | None = None,
        request_id: UUID | None = None,
    ) -> AlarmRun:
        async with self._lock:
            if request_id is not None and request_id in self._runs:
                if self._requests.get(request_id) != (profile, duration_seconds):
                    raise RequestConflictError(
                        "Request ID already used with different parameters"
                    )
                return self._runs[request_id]
            if self.is_running:
                raise AlarmAlreadyRunningError("Daylight alarm is already running")

            selected = select_profile(self._configuration.load(), profile)
            if duration_seconds is not None:
                selected = selected.model_copy(
                    update={"duration_seconds": duration_seconds}
                )
            try:
                client = self._clients.create(self._credentials.get())
            except HueUnavailableError:
                raise
            except Exception as error:
                raise HueUnavailableError(
                    "Could not initialize Hue Bridge connection"
                ) from error
            try:
                rooms = await client.list_rooms()
                resolved = resolve_profile(selected, rooms)
                config = resolved.config
                await client.watch_room(config.room.id)
                await client.activate_scene(
                    config.scene.id, brightness=START_BRIGHTNESS
                )
            except BaseException as error:
                await self._close(client)
                if isinstance(
                    error,
                    (
                        HueUnavailableError,
                        SceneNotFoundError,
                        SceneDoesNotBelongToRoomError,
                        LightingOverrideError,
                    ),
                ):
                    raise
                if not isinstance(error, Exception):
                    raise
                raise HueUnavailableError(
                    "Could not communicate with Hue Bridge"
                ) from error

            run = AlarmRun(request_id or uuid4(), config.duration_seconds)
            if len(self._runs) >= 256:
                oldest = next(iter(self._runs))
                del self._runs[oldest]
                self._requests.pop(oldest, None)
            self._runs[run.run_id] = run
            if request_id is not None:
                self._requests[request_id] = (profile, duration_seconds)
            self._task = asyncio.create_task(
                self._run(client, resolved, run),
                eager_start=True,
            )
            self._task.add_done_callback(self._finished)
            return run

    async def stop(self) -> None:
        async with self._lock:
            task = self._task
            if task is None or task.done():
                return
            if next(reversed(self._runs.values())).state == "running":
                task.cancel()
            with suppress(asyncio.CancelledError):
                await task

    async def _run(
        self,
        client: HueClient,
        resolved: ResolvedAlarm,
        run: AlarmRun,
    ) -> None:
        fade = asyncio.create_task(self._fade(client, resolved))
        overridden = asyncio.create_task(client.wait_for_override())
        try:
            finished, _ = await asyncio.wait(
                (fade, overridden), return_when=asyncio.FIRST_COMPLETED
            )
            if overridden in finished:
                overridden.result()
                run.state = "overridden"
                logger.info(
                    "Daylight alarm stopped after another control changed the lights"
                )
            else:
                fade.result()
                run.state = "completed"
        except LightingOverrideError:
            run.state = "overridden"
            logger.info(
                "Daylight alarm stopped after another control changed the lights"
            )
        except asyncio.CancelledError:
            run.state = "stopped"
            raise
        except Exception:
            run.state = "failed"
            logger.exception("Daylight alarm failed during execution")
        finally:
            fade.cancel()
            overridden.cancel()
            await asyncio.gather(fade, overridden, return_exceptions=True)
            await self._close(client)

    async def _fade(
        self,
        client: HueClient,
        resolved: ResolvedAlarm,
    ) -> None:
        config = resolved.config
        elapsed = 0.0
        while elapsed < config.duration_seconds:
            delay = min(self._step_interval, config.duration_seconds - elapsed)
            await self._sleep(delay)
            elapsed += delay
            progress = elapsed / config.duration_seconds
            brightness = (
                START_BRIGHTNESS + (resolved.brightness - START_BRIGHTNESS) * progress
            )
            await client.set_brightness(config.room.id, brightness)
        if config.after_alarm is not None:
            assert resolved.after_brightness is not None
            await self._sleep(config.after_alarm.delay_seconds)
            await client.activate_scene(
                config.after_alarm.scene.id, brightness=resolved.after_brightness
            )

    def _finished(self, task: asyncio.Task[None]) -> None:
        if self._task is task:
            self._task = None
        if not task.cancelled():
            task.exception()

    @staticmethod
    async def _close(client: HueClient) -> None:
        try:
            await client.close()
        except Exception:
            logger.warning("Could not close Hue client", exc_info=True)
