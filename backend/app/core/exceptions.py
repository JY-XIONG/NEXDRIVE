class AppError(Exception):
    """A safe business error suitable for returning to API clients."""

    def __init__(self, message: str, status_code: int = 400, code: str = "business_error"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


class ConfigurationError(AppError):
    def __init__(self, message: str):
        super().__init__(message, status_code=503, code="configuration_missing")


class ExternalServiceError(AppError):
    def __init__(self, message: str):
        super().__init__(message, status_code=502, code="external_service_error")


class NotFoundError(AppError):
    def __init__(self, message: str):
        super().__init__(message, status_code=404, code="not_found")


class ConflictError(AppError):
    def __init__(self, message: str):
        super().__init__(message, status_code=409, code="conflict")
