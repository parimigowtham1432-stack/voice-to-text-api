"""FastAPI dependency injection utilities."""

from typing import Annotated
from fastapi import Depends
from app.config import Settings, get_settings
from app.services.model_manager import ModelManager, get_model_manager

SettingsDep = Annotated[Settings, Depends(get_settings)]
ModelManagerDep = Annotated[ModelManager, Depends(get_model_manager)]
