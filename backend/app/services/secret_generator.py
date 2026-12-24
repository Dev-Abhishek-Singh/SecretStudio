"""Cryptographically secure random secret generation service.

Uses Python's standard ``secrets`` module (OS CSPRNG) and Python 3.15 explicit
``lazy import`` statements so optional/format-specific modules are only loaded
when actually needed.
"""

import secrets
from dataclasses import dataclass
lazy import base64
lazy import math
lazy import string
lazy import uuid

from app.schemas import (
    PresetInfo,
    SecretFormat,
    SecretGenerateRequest,
    SecretItem,
    SecretStrength,
)

# Curated special characters safe for most env files, configs, and headers.
SPECIAL_CHARS = "!@#$%^&*()-_=+[]{}|;:,.<>?/~"
AMBIGUOUS_CHARS = frozenset("0O1lI")


@dataclass(frozen=True, slots=True)
class SecretPreset:
    """Immutable definition for a recommended server-secret preset."""

    name: str
    description: str
    request: SecretGenerateRequest


SECRET_PRESETS: dict[str, SecretPreset] = {
    "jwt": SecretPreset(
        name="jwt",
        description="High-entropy URL-safe signing secret for JWT tokens (HS256/HS512).",
        request=SecretGenerateRequest(length=64, format=SecretFormat.URLSAFE),
    ),
    "session": SecretPreset(
        name="session",
        description="Cryptographic hex secret for HTTP session cookies and CSRF protection.",
        request=SecretGenerateRequest(length=64, format=SecretFormat.HEX),
    ),
    "api_key": SecretPreset(
        name="api_key",
        description="Prefixed URL-safe API key suitable for server-to-server authentication.",
        request=SecretGenerateRequest(length=48, format=SecretFormat.API_KEY, prefix="sk_"),
    ),
    "database_password": SecretPreset(
        name="database_password",
        description="Strong mixed-character password excluding visually ambiguous symbols.",
        request=SecretGenerateRequest(
            length=32,
            format=SecretFormat.PASSWORD,
            include_uppercase=True,
            include_lowercase=True,
            include_digits=True,
            include_special=True,
            exclude_ambiguous=True,
        ),
    ),
    "webhook_signing": SecretPreset(
        name="webhook_signing",
        description="Prefixed webhook HMAC signing secret.",
        request=SecretGenerateRequest(
            length=48,
            format=SecretFormat.API_KEY,
            prefix="whsec_",
        ),
    ),
    "encryption_key": SecretPreset(
        name="encryption_key",
        description="Base64-encoded 256-bit (32-byte) key for symmetric encryption.",
        request=SecretGenerateRequest(length=44, format=SecretFormat.BASE64),
    ),
}


def list_presets() -> list[PresetInfo]:
    """Return public metadata for all built-in server secret presets."""
    return [
        PresetInfo(
            name=preset.name,
            description=preset.description,
            format=preset.request.format,
            length=preset.request.length,
            prefix=preset.request.prefix,
        )
        for preset in SECRET_PRESETS.values()
    ]


def _classify_strength(entropy_bits: float) -> SecretStrength:
    """Map estimated entropy in bits to a qualitative strength label."""
    if entropy_bits < 64:
        return SecretStrength.WEAK
    if entropy_bits < 96:
        return SecretStrength.MODERATE
    if entropy_bits < 128:
        return SecretStrength.STRONG
    return SecretStrength.VERY_STRONG


def _calculate_entropy(length: int, alphabet_size: int) -> float:
    """Calculate pool entropy in bits: length * log2(alphabet_size)."""
    if length <= 0 or alphabet_size <= 1:
        return 0.0
    return round(length * math.log2(alphabet_size), 2)


def _filter_chars(chars: str, *, exclude_ambiguous: bool, exclude_chars: str) -> str:
    """Remove ambiguous and user-excluded characters from a character pool."""
    blocked = set(exclude_chars)
    if exclude_ambiguous:
        blocked |= AMBIGUOUS_CHARS
    return "".join(ch for ch in chars if ch not in blocked)


def _shuffle_secure(items: list[str]) -> None:
    """Shuffle a list in place using Fisher-Yates with OS CSPRNG."""
    for i in range(len(items) - 1, 0, -1):
        j = secrets.randbelow(i + 1)
        items[i], items[j] = items[j], items[i]


def _generate_password(req: SecretGenerateRequest) -> tuple[str, float]:
    """Generate a random secret guaranteeing every enabled character class."""
    groups: list[str] = []

    if req.include_uppercase:
        groups.append(string.ascii_uppercase)
    if req.include_lowercase:
        groups.append(string.ascii_lowercase)
    if req.include_digits:
        groups.append(string.digits)
    if req.include_special:
        groups.append(SPECIAL_CHARS)

    filtered_groups = [
        filtered
        for raw_group in groups
        if (
            filtered := _filter_chars(
                raw_group,
                exclude_ambiguous=req.exclude_ambiguous,
                exclude_chars=req.exclude_chars,
            )
        )
    ]

    if not filtered_groups:
        raise ValueError("Character exclusions removed all available characters.")

    pool = "".join(dict.fromkeys("".join(filtered_groups)))
    if len(pool) < 2:
        raise ValueError("Character pool must contain at least 2 distinct characters.")

    # Guarantee at least one character from each active class.
    chosen = [secrets.choice(group) for group in filtered_groups]
    remaining = req.length - len(chosen)
    if remaining < 0:
        raise ValueError(
            f"Secret length ({req.length}) is too short for "
            f"{len(filtered_groups)} required character classes."
        )

    chosen.extend(secrets.choice(pool) for _ in range(remaining))
    _shuffle_secure(chosen)

    value = f"{req.prefix}{''.join(chosen)}"
    entropy = _calculate_entropy(req.length, len(pool))
    return value, entropy


def _generate_alphanumeric(req: SecretGenerateRequest) -> tuple[str, float]:
    """Generate an alphanumeric secret (A-Z, a-z, 0-9)."""
    pool = _filter_chars(
        string.ascii_letters + string.digits,
        exclude_ambiguous=req.exclude_ambiguous,
        exclude_chars=req.exclude_chars,
    )
    if len(pool) < 2:
        raise ValueError("Character pool must contain at least 2 distinct characters.")

    body = "".join(secrets.choice(pool) for _ in range(req.length))
    return f"{req.prefix}{body}", _calculate_entropy(req.length, len(pool))


def _generate_hex(req: SecretGenerateRequest) -> tuple[str, float]:
    """Generate a lowercase hexadecimal secret of exact requested length."""
    nbytes = (req.length + 1) // 2
    body = secrets.token_hex(nbytes)[: req.length]
    return f"{req.prefix}{body}", _calculate_entropy(req.length, 16)


def _generate_urlsafe(req: SecretGenerateRequest) -> tuple[str, float]:
    """Generate a URL-safe base64 token trimmed to exact requested length."""
    nbytes = math.ceil(req.length * 3 / 4) + 2
    body = secrets.token_urlsafe(nbytes)[: req.length]
    return f"{req.prefix}{body}", _calculate_entropy(req.length, 64)


def _generate_base64(req: SecretGenerateRequest) -> tuple[str, float]:
    """Generate a standard base64 token of exact requested length."""
    nbytes = math.ceil(req.length * 3 / 4)
    encoded = base64.b64encode(secrets.token_bytes(nbytes)).decode("ascii")
    body = encoded[: req.length]
    # Entropy is bounded by the random bytes represented by the returned length.
    effective_bits = round(min(nbytes * 8, req.length * 6), 2)
    return f"{req.prefix}{body}", effective_bits


def _generate_api_key(req: SecretGenerateRequest) -> tuple[str, float]:
    """Generate an API key with optional prefix and high-entropy URL-safe body."""
    prefix = req.prefix or "sk_"
    nbytes = math.ceil(req.length * 3 / 4) + 2
    body = secrets.token_urlsafe(nbytes)[: req.length]
    return f"{prefix}{body}", _calculate_entropy(req.length, 64)


def _generate_uuid4(req: SecretGenerateRequest) -> tuple[str, float]:
    """Generate a random UUIDv4 string (122 bits of entropy per RFC 4122)."""
    return f"{req.prefix}{uuid.uuid4()}", 122.0


def generate_secret(req: SecretGenerateRequest) -> SecretItem:
    """Generate a single cryptographically secure secret matching ``req``."""
    generators = {
        SecretFormat.PASSWORD: _generate_password,
        SecretFormat.ALPHANUMERIC: _generate_alphanumeric,
        SecretFormat.HEX: _generate_hex,
        SecretFormat.URLSAFE: _generate_urlsafe,
        SecretFormat.BASE64: _generate_base64,
        SecretFormat.API_KEY: _generate_api_key,
        SecretFormat.UUID4: _generate_uuid4,
    }
    value, entropy_bits = generators[req.format](req)
    return SecretItem(
        value=value,
        length=len(value),
        format=req.format,
        entropy_bits=entropy_bits,
        strength=_classify_strength(entropy_bits),
    )


def generate_secrets(req: SecretGenerateRequest) -> list[SecretItem]:
    """Generate ``req.count`` independent random secrets."""
    return [generate_secret(req) for _ in range(req.count)]
