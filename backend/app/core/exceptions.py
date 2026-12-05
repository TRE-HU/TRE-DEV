"""Domain exceptions mapped cleanly to HTTP error responses without leaking internals (A10:2025)."""


class TREError(Exception):
    status_code: int = 400
    code: str = "tre_error"

    def __init__(
        self,
        detail: str,
        *,
        code: str | None = None,
        status_code: int | None = None,
        field_errors: dict[str, str] | None = None,
    ):
        super().__init__(detail)
        self.detail = detail
        self.field_errors = field_errors
        if code is not None:
            self.code = code
        if status_code is not None:
            self.status_code = status_code


class UnauthorizedError(TREError):
    status_code = 401
    code = "unauthorized"


class ForbiddenError(TREError):
    status_code = 403
    code = "forbidden"


class NotFoundError(TREError):
    status_code = 404
    code = "not_found"


class OverwriteRejectedError(TREError):
    """Soft WORM violation: origin or existing object cannot be overwritten."""

    status_code = 409
    code = "overwrite_rejected"


class StateConflictError(TREError):
    """Dataset or workflow entity is not in a valid state for the requested action."""

    status_code = 409
    code = "state_conflict"


class GoneError(TREError):
    """Expired or already-consumed verification token/link."""

    status_code = 410
    code = "gone"


class DomainValidationError(TREError):
    """Business rule or input validation failure."""

    status_code = 422
    code = "validation_error"


class PayloadTooLargeError(TREError):
    status_code = 413
    code = "payload_too_large"


class TooManyRequestsError(TREError):
    status_code = 429
    code = "too_many_requests"


class ServiceUnavailableError(TREError):
    status_code = 503
    code = "service_unavailable"
