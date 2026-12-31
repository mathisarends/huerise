from dishka import Provider, Scope, provide

from huerise.features.alarms.application import (
    AlarmService,
    CheckReadiness,
    ClaimDue,
    Dispatch,
    Heartbeat,
    ProbeStorage,
    RunAccess,
    RunControl,
)
from huerise.features.alarms.domain import AlarmRepository, RunRepository

from .readiness import CheckStorage
from .repository import SqlAlarmRepository
from .runs import SqlRuns


class AlarmProvider(Provider):
    scope = Scope.REQUEST
    repository = provide(SqlAlarmRepository, provides=AlarmRepository)
    runs = provide(SqlRuns, provides=RunRepository)
    heartbeat = provide(Heartbeat, scope=Scope.APP)
    probe = provide(CheckStorage, provides=ProbeStorage)
    readiness = provide(CheckReadiness)
    service = provide(AlarmService)
    claim = provide(ClaimDue)
    access = provide(RunAccess, scope=Scope.APP)
    control = provide(RunControl, scope=Scope.APP)
    dispatch = provide(Dispatch, scope=Scope.APP)
