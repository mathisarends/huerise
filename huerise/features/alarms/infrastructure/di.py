from dishka import Provider, Scope, provide

from huerise.features.alarms.application import AlarmService, ClaimDue, Dispatch
from huerise.features.alarms.domain import AlarmRepository

from .repository import SqlAlarmRepository


class AlarmProvider(Provider):
    scope = Scope.REQUEST
    repository = provide(SqlAlarmRepository, provides=AlarmRepository)
    service = provide(AlarmService)
    claim = provide(ClaimDue)
    dispatch = provide(Dispatch)
