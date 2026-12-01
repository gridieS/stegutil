class StegError(Exception):
    pass


class UnsupportedFormatError(StegError):
    pass


class UnsupportedModeError(StegError):
    pass


class CapacityError(StegError):
    pass


class PayloadError(StegError):
    pass


class LayoutError(StegError):
    pass
