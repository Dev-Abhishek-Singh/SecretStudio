"""Health and readiness probe endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.config import Settings, get_settings
from app.schemas import HealthResponse

router = APIRouter(tags=["health"])

SettingsDep = Annotated[Settings, Depends(get_settings)]


@router.get("/health", response_model=HealthResponse, summary="Liveness probe")
def health_check(settings: SettingsDep) -> HealthResponse:
    """Return service liveness metadata."""
    return HealthResponse(
        status="ok",
        version=settings.app_version,
        environment=settings.environment,
    )


@router.get("/ready", response_model=HealthResponse, summary="Readiness probe")
def readiness_check(settings: SettingsDep) -> HealthResponse:
    """Return service readiness metadata."""
    return HealthResponse(
        status="ready",
        version=settings.app_version,
        environment=settings.environment,
    )
