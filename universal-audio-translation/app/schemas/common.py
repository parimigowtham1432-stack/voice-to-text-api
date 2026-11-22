"""Standardized API response schemas and envelopes."""

from datetime import datetime, timezone
from typing import Generic, Optional, TypeVar, Any
from pydantic import BaseModel, Field

T = TypeVar("T")


class ResponseMetadata(BaseModel):
    """Execution metadata included in standard responses."""

    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC timestamp of the response generation",
    )
    provider: Optional[str] = Field(
        default=None,
        description="Name of the AI provider that served the request",
    )
    model: Optional[str] = Field(
        default=None,
        description="Model name/version utilized for the request",
    )
    processing_time_ms: Optional[float] = Field(
        default=None,
        description="Total processing time in milliseconds",
    )


class StandardResponse(BaseModel, Generic[T]):
    """Unified standardized response envelope for all API endpoints."""

    success: bool = Field(
        default=True,
        description="Indicates if the operation succeeded",
    )
    data: Optional[T] = Field(
        default=None,
        description="Payload returned by the endpoint on success",
    )
    error: Optional[str] = Field(
        default=None,
        description="Error message detailing the failure when success is False",
    )
    metadata: ResponseMetadata = Field(
        default_factory=ResponseMetadata,
        description="Request and provider metadata",
    )
