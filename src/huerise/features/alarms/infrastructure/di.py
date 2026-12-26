from dishka import Provider, Scope, provide

from huerise.features.alarms.application.scheduler import ClaimDue, Dispatch
from huerise.features.alarms.application.service import AlarmService, Clock
from huerise.features.alarms.domain.repository import AlarmRepository
from huerise.features.alarms.infrastructure.repository import SqlAlarmRepository


class AlarmProvider(Provider):
    scope = Scope.REQUEST
    clock = provide(Clock, scope=Scope.APP)
    repository = provide(SqlAlarmRepository, provides=AlarmRepository)
    service = provide(AlarmService)
    claim = provide(ClaimDue)
    dispatch = provide(Dispatch)
