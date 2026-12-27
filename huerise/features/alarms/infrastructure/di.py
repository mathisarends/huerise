from dishka import Provider, Scope, provide

from huerise.features.alarms.application import (
    AlarmService,
    ClaimDue,
    Dispatch,
    RunAccess,
    RunControl,
)
from huerise.features.alarms.domain import AlarmRepository, RunRepository

from .repository import SqlAlarmRepository
from .runs import SqlRuns


class AlarmProvider(Provider):
    scope = Scope.REQUEST
    repository = provide(SqlAlarmRepository, provides=AlarmRepository)
    runs = provide(SqlRuns, provides=RunRepository)
    service = provide(AlarmService)
    claim = provide(ClaimDue)
    access = provide(RunAccess, scope=Scope.APP)
    control = provide(RunControl, scope=Scope.APP)
    dispatch = provide(Dispatch, scope=Scope.APP)
