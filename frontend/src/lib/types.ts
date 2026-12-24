export type SecretFormat =
  | "password"
  | "alphanumeric"
  | "hex"
  | "urlsafe"
  | "base64"
  | "api_key"
  | "uuid4";

export type SecretStrength = "weak" | "moderate" | "strong" | "very_strong";

export interface SecretGenerateRequest {
  length: number;
  count: number;
  format: SecretFormat;
  include_uppercase: boolean;
  include_lowercase: boolean;
  include_digits: boolean;
  include_special: boolean;
  exclude_ambiguous: boolean;
  exclude_chars: string;
  prefix: string;
}

export interface SecretItem {
  value: string;
  length: number;
  format: SecretFormat;
  entropy_bits: number;
  strength: SecretStrength;
}

export interface SecretGenerateResponse {
  secrets: SecretItem[];
  count: number;
  algorithm: string;
}

export interface PresetInfo {
  name: string;
  description: string;
  format: SecretFormat;
  length: number;
  prefix: string;
}

export interface PresetListResponse {
  presets: PresetInfo[];
}

export interface HealthResponse {
  status: string;
  version: string;
  environment: string;
}

export const FORMAT_META: Record<
  SecretFormat,
  { label: string; hint: string }
> = {
  password: { label: "Password", hint: "Mixed character classes" },
  alphanumeric: { label: "Alphanumeric", hint: "A–Z, a–z, 0–9" },
  hex: { label: "Hex", hint: "Lowercase hexadecimal" },
  urlsafe: { label: "URL-safe", hint: "Base64url token" },
  base64: { label: "Base64", hint: "Standard Base64" },
  api_key: { label: "API Key", hint: "Prefixed bearer token" },
  uuid4: { label: "UUID v4", hint: "RFC 4122 random ID" },
};
