"""Unit tests for the secret generator service."""

import re
import string
import uuid

import pytest
from pydantic import ValidationError

from app.schemas import SecretFormat, SecretGenerateRequest, SecretStrength
from app.services.secret_generator import (
    AMBIGUOUS_CHARS,
    SPECIAL_CHARS,
    generate_secret,
    generate_secrets,
    list_presets,
)


def test_password_includes_all_enabled_classes() -> None:
    req = SecretGenerateRequest(length=32, format=SecretFormat.PASSWORD)
    item = generate_secret(req)

    assert item.length == 32
    assert item.format == SecretFormat.PASSWORD
    assert item.strength == SecretStrength.VERY_STRONG
    assert any(ch in string.ascii_uppercase for ch in item.value)
    assert any(ch in string.ascii_lowercase for ch in item.value)
    assert any(ch in string.digits for ch in item.value)
    assert any(ch in SPECIAL_CHARS for ch in item.value)


def test_password_is_unique_every_time() -> None:
    req = SecretGenerateRequest(length=32, count=20, format=SecretFormat.PASSWORD)
    items = generate_secrets(req)
    values = {item.value for item in items}
    assert len(values) == 20


def test_password_exclude_ambiguous_and_custom_chars() -> None:
    req = SecretGenerateRequest(
        length=64,
        format=SecretFormat.PASSWORD,
        exclude_ambiguous=True,
        exclude_chars="@#$",
    )
    item = generate_secret(req)
    assert not any(ch in AMBIGUOUS_CHARS for ch in item.value)
    assert not any(ch in "@#$" for ch in item.value)


def test_password_requires_at_least_one_character_class() -> None:
    with pytest.raises(ValidationError):
        SecretGenerateRequest(
            length=16,
            format=SecretFormat.PASSWORD,
            include_uppercase=False,
            include_lowercase=False,
            include_digits=False,
            include_special=False,
        )


def test_password_raises_when_all_chars_excluded() -> None:
    req = SecretGenerateRequest(
        length=16,
        format=SecretFormat.PASSWORD,
        include_uppercase=False,
        include_lowercase=False,
        include_digits=True,
        include_special=False,
        exclude_chars=string.digits,
    )
    with pytest.raises(ValueError, match="removed all available characters"):
        generate_secret(req)


def test_alphanumeric_format() -> None:
    req = SecretGenerateRequest(length=40, format=SecretFormat.ALPHANUMERIC)
    item = generate_secret(req)
    assert item.length == 40
    assert re.fullmatch(r"[A-Za-z0-9]{40}", item.value)


def test_hex_format() -> None:
    req = SecretGenerateRequest(length=48, format=SecretFormat.HEX)
    item = generate_secret(req)
    assert item.length == 48
    assert re.fullmatch(r"[0-9a-f]{48}", item.value)


def test_urlsafe_format() -> None:
    req = SecretGenerateRequest(length=50, format=SecretFormat.URLSAFE)
    item = generate_secret(req)
    assert item.length == 50
    assert re.fullmatch(r"[A-Za-z0-9_-]{50}", item.value)


def test_base64_format() -> None:
    req = SecretGenerateRequest(length=44, format=SecretFormat.BASE64)
    item = generate_secret(req)
    assert item.length == 44
    assert re.fullmatch(r"[A-Za-z0-9+/=]{44}", item.value)


def test_api_key_format_default_and_custom_prefix() -> None:
    default_item = generate_secret(SecretGenerateRequest(length=32, format=SecretFormat.API_KEY))
    assert default_item.value.startswith("sk_")
    assert default_item.length == 35

    custom_item = generate_secret(
        SecretGenerateRequest(length=32, format=SecretFormat.API_KEY, prefix="srv_live_")
    )
    assert custom_item.value.startswith("srv_live_")
    assert custom_item.length == len("srv_live_") + 32


def test_uuid4_format() -> None:
    item = generate_secret(SecretGenerateRequest(format=SecretFormat.UUID4))
    parsed = uuid.UUID(item.value)
    assert parsed.version == 4
    assert item.entropy_bits == 122.0


def test_list_presets_returns_expected_names() -> None:
    names = {preset.name for preset in list_presets()}
    assert {"jwt", "session", "api_key", "database_password", "webhook_signing"} <= names
