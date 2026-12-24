"""Pydantic request and response schemas for the API."""

from enum import StrEnum

from pydantic import BaseModel, Field, model_validator


class SecretFormat(StrEnum):
    """Supported secret output formats."""

    PASSWORD = "password"  # noqa: S105 (enum label, not a credential)
    ALPHANUMERIC = "alphanumeric"
    HEX = "hex"
    URLSAFE = "urlsafe"
    BASE64 = "base64"
    API_KEY = "api_key"
    UUID4 = "uuid4"


class SecretStrength(StrEnum):
    """Estimated strength category based on entropy in bits."""

    WEAK = "weak"
    MODERATE = "moderate"
    STRONG = "strong"
    VERY_STRONG = "very_strong"


class SecretGenerateRequest(BaseModel):
    """Configuration options for generating one or more server secrets."""

    length: int = Field(
        default=32,
        ge=12,
        le=512,
        description="Desired secret length (for hex/base64/urlsafe, exact character count; "
        "ignored for uuid4).",
    )
    count: int = Field(
        default=1,
        ge=1,
        le=25,
        description="Number of independent random secrets to generate.",
    )
    format: SecretFormat = Field(
        default=SecretFormat.PASSWORD,
        description="Format/encoding of the generated secret.",
    )
    include_uppercase: bool = Field(
        default=True,
        description="Include uppercase ASCII letters (password format).",
    )
    include_lowercase: bool = Field(
        default=True,
        description="Include lowercase ASCII letters (password format).",
    )
    include_digits: bool = Field(
        default=True,
        description="Include digits 0-9 (password format).",
    )
    include_special: bool = Field(
        default=True,
        description="Include special characters (password format).",
    )
    exclude_ambiguous: bool = Field(
        default=False,
        description="Exclude visually ambiguous characters such as 0, O, 1, l, I.",
    )
    exclude_chars: str = Field(
        default="",
        max_length=64,
        description="Specific characters to exclude from password/alphanumeric secrets.",
    )
    prefix: str = Field(
        default="",
        max_length=32,
        pattern=r"^[a-zA-Z0-9_-]*$",
        description="Optional prefix prepended to the secret (e.g., 'sk_live_').",
    )

    @model_validator(mode="after")
    def validate_character_classes(self) -> SecretGenerateRequest:
        """Ensure at least one character class is enabled for password format."""
        if self.format == SecretFormat.PASSWORD and not any(
            (
                self.include_uppercase,
                self.include_lowercase,
                self.include_digits,
                self.include_special,
            )
        ):
            raise ValueError(
                "At least one character class must be enabled "
                "(uppercase, lowercase, digits, or special)."
            )
        return self


class SecretItem(BaseModel):
    """A single generated secret with its security metadata."""

    value: str = Field(description="The generated cryptographically secure secret.")
    length: int = Field(description="Length of the generated secret string.")
    format: SecretFormat = Field(description="Format used to generate the secret.")
    entropy_bits: float = Field(description="Estimated entropy in bits.")
    strength: SecretStrength = Field(description="Qualitative strength rating.")


class SecretGenerateResponse(BaseModel):
    """Response payload containing generated secrets."""

    secrets: list[SecretItem]
    count: int
    algorithm: str = "CSPRNG (Python secrets)"


class PresetInfo(BaseModel):
    """Metadata describing a built-in server secret preset."""

    name: str
    description: str
    format: SecretFormat
    length: int
    prefix: str = ""


class PresetListResponse(BaseModel):
    """Response payload listing available server secret presets."""

    presets: list[PresetInfo]


class HealthResponse(BaseModel):
    """Health and readiness probe response."""

    status: str
    version: str
    environment: str
