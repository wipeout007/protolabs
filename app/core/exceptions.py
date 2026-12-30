

"""Business errors. Standard error response."""

from typing import Any


class AppError(Exception):
    status_code = 422
    code = "APPLICATION_ERROR"
    message = "The request could not be processed"

    def __init__(self, details: list[dict[str, Any]] | None = None) -> None:
        super().__init__(self.message)
        self.details = details or []


class TooManyPackagesError(AppError):
    code = "TOO_MANY_PACKAGES"
    message = "Too many packages in one request"


class DuplicatePackageIdError(AppError):
    code = "DUPLICATE_PACKAGE_ID"
    message = "Package ids must be unique"


class UnpackablePackagesError(AppError):
    code = "UNPACKABLE_PACKAGES"
    message = "Some packages do not fit in any box"
