class AppError(Exception):
    pass


class NotFoundError(AppError):
    def __init__(self, resource: str, key: str) -> None:
        super().__init__(f"{resource} '{key}' was not found")


class ConflictError(AppError):
    def __init__(self, resource: str, key: str) -> None:
        super().__init__(f"{resource} '{key}' already exists")


class BadRequestError(AppError):
    pass


class UnauthorizedError(AppError):
    pass


class ForbiddenError(AppError):
    pass


class LLMUnavailableError(AppError):
    pass
