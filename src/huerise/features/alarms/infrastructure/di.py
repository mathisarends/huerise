from dishka import Provider, Scope, provide

from huerise.features.alarms.application import AlarmService, ClaimDue, Clock, Dispatch
from huerise.features.alarms.domain import AlarmRepository
from huerise.features.alarms.infrastructure.repository import SqlAlarmRepository


class AlarmProvider(Provider):
    scope = Scope.REQUEST
    clock = provide(Clock, scope=Scope.APP)
    repository = provide(SqlAlarmRepository, provides=AlarmRepository)
    service = provide(AlarmService)
    claim = provide(ClaimDue)
    dispatch = provide(Dispatch)
