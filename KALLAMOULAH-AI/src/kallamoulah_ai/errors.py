"""Application errors exposed by the HTTP API."""


class AssistantError(Exception):
    """An expected error that can be safely returned to an API client."""

    def __init__(self, message: str, status_code: int) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
