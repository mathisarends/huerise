from dishka import Provider, Scope, provide

from huerise.features.alarms.application import AlarmService, ClaimDue, Dispatch
from huerise.features.alarms.domain import AlarmRepository, RunRepository

from .repository import SqlAlarmRepository
from .runs import SqlRuns


class AlarmProvider(Provider):
    scope = Scope.REQUEST
    repository = provide(SqlAlarmRepository, provides=AlarmRepository)
    runs = provide(SqlRuns, provides=RunRepository)
    service = provide(AlarmService)
    claim = provide(ClaimDue)
    dispatch = provide(Dispatch)
