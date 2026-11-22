"""Model discovery and active model information endpoints."""

import time
from fastapi import APIRouter
from app.api.deps import ModelManagerDep
from app.schemas.common import ResponseMetadata
from app.schemas.models import (
    ActiveModelData,
    ActiveModelResponse,
    ModelsListData,
    ModelsListResponse,
)

router = APIRouter()


@router.get(
    "",
    response_model=ModelsListResponse,
    summary="List Registered AI Models",
    description="Retrieve all registered models and providers, including their status (active, ready, planned).",
)
@router.get(
    "/",
    response_model=ModelsListResponse,
    include_in_schema=False,
)
async def list_models(model_manager: ModelManagerDep) -> ModelsListResponse:
    start_time = time.perf_counter()
    models_data: ModelsListData = model_manager.list_models()
    elapsed_ms = (time.perf_counter() - start_time) * 1000

    return ModelsListResponse(
        success=True,
        data=models_data,
        metadata=ResponseMetadata(
            provider=model_manager.active_provider.provider_id,
            model=model_manager.active_provider.default_model,
            processing_time_ms=round(elapsed_ms, 2),
        ),
    )


@router.get(
    "/active",
    response_model=ActiveModelResponse,
    summary="Get Active Model Information",
    description="Retrieve operational details and parameters for the currently active AI provider model.",
)
async def get_active_model(model_manager: ModelManagerDep) -> ActiveModelResponse:
    start_time = time.perf_counter()
    active_data: ActiveModelData = model_manager.get_active_model_info()
    elapsed_ms = (time.perf_counter() - start_time) * 1000

    return ActiveModelResponse(
        success=True,
        data=active_data,
        metadata=ResponseMetadata(
            provider=active_data.provider,
            model=active_data.parameters.get("model_name"),
            processing_time_ms=round(elapsed_ms, 2),
        ),
    )
