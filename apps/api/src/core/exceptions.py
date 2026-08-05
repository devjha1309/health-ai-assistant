class DomainException(Exception):
    """Base domain exception."""

    def __init__(self, message: str, code: str = "domain_error") -> None:
        self.message = message
        self.code = code
        super().__init__(message)


class NotFoundError(DomainException):
    def __init__(self, resource: str, identifier: str | None = None) -> None:
        msg = f"{resource} not found"
        if identifier:
            msg = f"{resource} '{identifier}' not found"
        super().__init__(msg, code="not_found")


class AlreadyExistsError(DomainException):
    def __init__(self, resource: str, field: str) -> None:
        super().__init__(f"{resource} with this {field} already exists", code="already_exists")


class AuthenticationError(DomainException):
    def __init__(self, message: str = "Authentication failed") -> None:
        super().__init__(message, code="authentication_error")


class AuthorizationError(DomainException):
    def __init__(self, message: str = "Not authorized") -> None:
        super().__init__(message, code="authorization_error")


class ValidationError(DomainException):
    def __init__(self, message: str) -> None:
        super().__init__(message, code="validation_error")


class ExternalServiceError(DomainException):
    def __init__(self, service: str, message: str) -> None:
        super().__init__(f"{service}: {message}", code="external_service_error")
