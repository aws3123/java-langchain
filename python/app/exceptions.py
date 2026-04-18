"""Custom exception types for the FastAPI layer."""

from fastapi import HTTPException, status


class ServiceError(HTTPException):
    def __init__(self, message: str, trace_id: str | None = None):
        super().__init__(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"message": message, "traceId": trace_id},
        )
