"""Health check endpoint."""

import time
from typing import Any, Dict
from fastapi import APIRouter
from app.api.deps import ModelManagerDep
from app.schemas.common import ResponseMetadata, StandardResponse

router = APIRouter()


@router.get(
    "/health",
    response_model=StandardResponse[Dict[str, Any]],
    summary="System and Provider Health Check",
    description="Check the operational health of the API server and the active AI model provider.",
)
async def check_health(model_manager: ModelManagerDep) -> StandardResponse[Dict[str, Any]]:
    start_time = time.perf_counter()
    health_data = await model_manager.check_health()
    elapsed_ms = (time.perf_counter() - start_time) * 1000

    return StandardResponse(
        success=True,
        data=health_data,
        metadata=ResponseMetadata(
            provider=health_data.get("active_provider"),
            model=health_data.get("active_model"),
            processing_time_ms=round(elapsed_ms, 2),
        ),
    )
