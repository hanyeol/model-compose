class TaskError(ValueError):
    code: str = "INVALID_REQUEST"

class ShutdownError(RuntimeError):
    pass

class InsufficientMemoryError(RuntimeError):
    code: str = "INSUFFICIENT_MEMORY"
