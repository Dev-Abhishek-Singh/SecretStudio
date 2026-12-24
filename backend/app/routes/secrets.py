"""Endpoints for generating random server secrets."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status

from app.config import Settings, get_settings
from app.limiter import limiter
from app.schemas import (
    PresetListResponse,
    SecretFormat,
    SecretGenerateRequest,
    SecretGenerateResponse,
)
from app.services.secret_generator import (
    SECRET_PRESETS,
    generate_secrets,
    list_presets,
)

router = APIRouter(prefix="/api/v1/secrets", tags=["secrets"])

SettingsDep = Annotated[Settings, Depends(get_settings)]


def _apply_no_store_headers(response: Response) -> None:
    """Prevent secrets from being cached by browsers, proxies, or CDNs."""
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, private"
    response.headers["Pragma"] = "no-cache"


def _enforce_bounds(req: SecretGenerateRequest, settings: Settings) -> None:
    """Enforce runtime-configured length and batch size bounds."""
    if req.format != SecretFormat.UUID4 and not (
        settings.min_secret_length <= req.length <= settings.max_secret_length
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=(
                f"Secret length must be between {settings.min_secret_length} "
                f"and {settings.max_secret_length}."
            ),
        )
    if req.count > settings.max_batch_size:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Batch count cannot exceed {settings.max_batch_size}.",
        )


@router.post(
    "/generate",
    response_model=SecretGenerateResponse,
    summary="Generate random secrets (POST)",
)
@limiter.limit(lambda: get_settings().rate_limit_generate)
def create_secrets(
    request: Request,
    response: Response,
    payload: SecretGenerateRequest,
    settings: SettingsDep,
) -> SecretGenerateResponse:
    """Generate one or more cryptographically secure random secrets."""
    _enforce_bounds(payload, settings)
    try:
        items = generate_secrets(payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    _apply_no_store_headers(response)
    return SecretGenerateResponse(secrets=items, count=len(items))


@router.get(
    "/generate",
    response_model=SecretGenerateResponse,
    summary="Generate random secrets (GET)",
)
@limiter.limit(lambda: get_settings().rate_limit_generate)
def get_secrets(
    request: Request,
    response: Response,
    settings: SettingsDep,
    length: Annotated[int, Query(ge=12, le=512)] = 32,
    count: Annotated[int, Query(ge=1, le=25)] = 1,
    secret_format: Annotated[SecretFormat, Query(alias="format")] = SecretFormat.PASSWORD,
    include_uppercase: Annotated[bool, Query()] = True,
    include_lowercase: Annotated[bool, Query()] = True,
    include_digits: Annotated[bool, Query()] = True,
    include_special: Annotated[bool, Query()] = True,
    exclude_ambiguous: Annotated[bool, Query()] = False,
    exclude_chars: Annotated[str, Query(max_length=64)] = "",
    prefix: Annotated[str, Query(max_length=32)] = "",
) -> SecretGenerateResponse:
    """Convenience GET endpoint to generate random server secrets via query params."""
    try:
        payload = SecretGenerateRequest(
            length=length,
            count=count,
            format=secret_format,
            include_uppercase=include_uppercase,
            include_lowercase=include_lowercase,
            include_digits=include_digits,
            include_special=include_special,
            exclude_ambiguous=exclude_ambiguous,
            exclude_chars=exclude_chars,
            prefix=prefix,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc

    _enforce_bounds(payload, settings)
    try:
        items = generate_secrets(payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    _apply_no_store_headers(response)
    return SecretGenerateResponse(secrets=items, count=len(items))


@router.get(
    "/presets",
    response_model=PresetListResponse,
    summary="List secret presets",
)
def get_presets() -> PresetListResponse:
    """List recommended presets for common server secrets."""
    return PresetListResponse(presets=list_presets())


@router.post(
    "/presets/{preset_name}",
    response_model=SecretGenerateResponse,
    summary="Generate secret from preset",
)
@limiter.limit(lambda: get_settings().rate_limit_generate)
def create_secret_from_preset(
    request: Request,
    response: Response,
    preset_name: str,
    settings: SettingsDep,
    count: Annotated[int, Query(ge=1, le=25)] = 1,
) -> SecretGenerateResponse:
    """Generate one or more secrets using a named preset configuration."""
    preset = SECRET_PRESETS.get(preset_name)
    if preset is None:
        available = ", ".join(sorted(SECRET_PRESETS))
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unknown preset '{preset_name}'. Available presets: {available}.",
        )

    payload = preset.request.model_copy(update={"count": count})
    _enforce_bounds(payload, settings)
    items = generate_secrets(payload)

    _apply_no_store_headers(response)
    return SecretGenerateResponse(secrets=items, count=len(items))
