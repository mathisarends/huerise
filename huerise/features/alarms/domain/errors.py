class InvalidSchedule(Exception):
    pass


class AlarmNotFound(Exception):
    pass


class AlarmChanged(Exception):
    pass


class NoNextOccurrence(Exception):
    pass


class NoSkippedOccurrence(Exception):
    pass


class RunChanged(Exception):
    pass


class RunNotFound(Exception):
    pass


class RunInactive(Exception):
    pass


class StopUnconfirmed(Exception):
    pass
