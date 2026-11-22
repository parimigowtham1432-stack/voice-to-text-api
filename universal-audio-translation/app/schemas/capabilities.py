"""Provider and system capability schemas."""

from typing import Dict, List
from pydantic import BaseModel, Field
from app.schemas.common import StandardResponse


class ProviderCapabilityInfo(BaseModel):
    """Detailed capabilities for an individual AI provider."""

    provider_id: str = Field(..., description="Identifier for the provider")
    display_name: str = Field(..., description="Human-readable provider name")
    is_available: bool = Field(..., description="True if provider is configured and ready")
    supported_tasks: List[str] = Field(..., description="List of supported tasks, e.g. ['transcribe', 'translate']")
    supported_audio_formats: List[str] = Field(..., description="List of supported MIME types")
    supported_languages: List[str] = Field(..., description="List of supported language codes or 'universal'")
    features: Dict[str, bool] = Field(default_factory=dict, description="Feature flags supported by provider")


class CapabilitiesData(BaseModel):
    """System-wide capabilities payload."""

    active_provider: str = Field(..., description="ID of the currently active default provider")
    available_providers: List[str] = Field(..., description="IDs of providers that are currently operational")
    all_registered_providers: List[str] = Field(..., description="IDs of all registered providers including planned ones")
    active_capabilities: ProviderCapabilityInfo = Field(..., description="Capabilities of the active provider")
    providers: Dict[str, ProviderCapabilityInfo] = Field(..., description="Capabilities mapped by provider ID")


class CapabilitiesResponse(StandardResponse[CapabilitiesData]):
    """Standard response model for system capabilities."""
    pass
