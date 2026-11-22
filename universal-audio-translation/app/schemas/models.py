"""Model and provider registry schemas."""

from typing import Any, Dict, List, Literal
from pydantic import BaseModel, Field
from app.schemas.common import StandardResponse

ModelStatus = Literal["active", "ready", "unconfigured", "planned"]


class ModelInfo(BaseModel):
    """Metadata representing an AI model or provider offering."""

    id: str = Field(..., description="Unique model identifier")
    name: str = Field(..., description="Display name of the model")
    provider: str = Field(..., description="Underlying provider key")
    status: ModelStatus = Field(..., description="Operational status of the model")
    description: str = Field(..., description="Brief description of the model and capabilities")
    supported_tasks: List[str] = Field(..., description="Tasks supported by model: transcribe, translate")
    is_default: bool = Field(default=False, description="Whether this is the currently default model")


class ModelsListData(BaseModel):
    """Payload for listing all registered models."""

    total: int = Field(..., description="Total number of registered models")
    active_model_id: str = Field(..., description="ID of the currently active model")
    models: List[ModelInfo] = Field(..., description="List of all models")


class ActiveModelData(BaseModel):
    """Payload representing currently active model."""

    id: str = Field(..., description="Active model identifier")
    name: str = Field(..., description="Display name")
    provider: str = Field(..., description="Provider identifier")
    status: ModelStatus = Field(..., description="Current status")
    supported_tasks: List[str] = Field(..., description="Supported tasks")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Active runtime configuration")


class ModelsListResponse(StandardResponse[ModelsListData]):
    """Standard response envelope for models list."""
    pass


class ActiveModelResponse(StandardResponse[ActiveModelData]):
    """Standard response envelope for active model."""
    pass
