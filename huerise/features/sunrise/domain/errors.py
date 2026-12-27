class InvalidProfiles(Exception):
    pass


class UnknownProfile(Exception):
    pass


class InvalidSunrise(Exception):
    pass


class UnknownScene(Exception):
    pass


class AmbiguousScene(Exception):
    pass


class BridgeUnavailable(Exception):
    def __init__(self, *, unsent: bool = False) -> None:
        super().__init__()
        self.unsent = unsent


class BridgeNotConfigured(Exception):
    pass


class SunriseInterrupted(Exception):
    pass
