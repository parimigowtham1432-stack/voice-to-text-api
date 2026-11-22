"""Capabilities discovery endpoint."""

import time
from fastapi import APIRouter
from app.api.deps import ModelManagerDep
from app.schemas.capabilities import CapabilitiesData, CapabilitiesResponse
from app.schemas.common import ResponseMetadata

router = APIRouter()


@router.get(
    "/capabilities",
    response_model=CapabilitiesResponse,
    summary="System and Provider Capabilities",
    description="Query supported tasks, audio formats, languages, and features across active and extensible providers.",
)
async def get_capabilities(model_manager: ModelManagerDep) -> CapabilitiesResponse:
    start_time = time.perf_counter()
    data: CapabilitiesData = model_manager.get_capabilities()
    elapsed_ms = (time.perf_counter() - start_time) * 1000

    return CapabilitiesResponse(
        success=True,
        data=data,
        metadata=ResponseMetadata(
            provider=data.active_provider,
            processing_time_ms=round(elapsed_ms, 2),
        ),
    )
