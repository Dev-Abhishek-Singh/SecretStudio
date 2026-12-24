"use client";

import * as React from "react";
import {
  AlertCircle,
  Check,
  Copy,
  Download,
  Eye,
  EyeOff,
  KeyRound,
  RefreshCw,
  Trash2,
} from "lucide-react";
import { toast } from "sonner";

import { ThemeToggle } from "@/components/theme-toggle";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Separator } from "@/components/ui/separator";
import { Slider } from "@/components/ui/slider";
import { Switch } from "@/components/ui/switch";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import {
  FORMAT_META,
  type PresetInfo,
  type PresetListResponse,
  type SecretFormat,
  type SecretGenerateRequest,
  type SecretGenerateResponse,
  type SecretItem,
  type SecretStrength,
} from "@/lib/types";
import { cn } from "@/lib/utils";

type CopyMode = "raw" | "env" | "export";

interface HistoryEntry {
  id: string;
  item: SecretItem;
  createdAt: string;
}

const DEFAULT_CONFIG: SecretGenerateRequest = {
  length: 32,
  count: 1,
  format: "password",
  include_uppercase: true,
  include_lowercase: true,
  include_digits: true,
  include_special: true,
  exclude_ambiguous: false,
  exclude_chars: "",
  prefix: "",
};

const PRESET_LABELS: Record<string, string> = {
  jwt: "JWT",
  session: "Session",
  api_key: "API Key",
  database_password: "Database",
  webhook_signing: "Webhook",
  encryption_key: "Encryption",
};

const STRENGTH_META: Record<
  SecretStrength,
  {
    label: string;
    variant: "danger" | "warning" | "secondary" | "success";
    barClass: string;
  }
> = {
  weak: { label: "Weak", variant: "danger", barClass: "bg-red-500" },
  moderate: {
    label: "Moderate",
    variant: "warning",
    barClass: "bg-amber-500",
  },
  strong: {
    label: "Strong",
    variant: "secondary",
    barClass: "bg-emerald-500/80",
  },
  very_strong: {
    label: "Very strong",
    variant: "success",
    barClass: "bg-emerald-500",
  },
};

function formatForCopy(value: string, mode: CopyMode, index: number): string {
  const key = index === 0 ? "APP_SECRET" : `APP_SECRET_${index + 1}`;
  if (mode === "env") return `${key}=${value}`;
  if (mode === "export") return `export ${key}="${value}"`;
  return value;
}

function maskSecret(value: string): string {
  return "•".repeat(Math.min(value.length, 48));
}

function formatTime(date: Date): string {
  return date.toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

export function SecretGenerator() {
  const [config, setConfig] =
    React.useState<SecretGenerateRequest>(DEFAULT_CONFIG);
  const [presets, setPresets] = React.useState<PresetInfo[]>([]);
  const [activePreset, setActivePreset] = React.useState<string | null>(null);
  const [secrets, setSecrets] = React.useState<SecretItem[]>([]);
  const [history, setHistory] = React.useState<HistoryEntry[]>([]);
  const [revealed, setRevealed] = React.useState(true);
  const [copyMode, setCopyMode] = React.useState<CopyMode>("raw");
  const [copiedId, setCopiedId] = React.useState<string | null>(null);
  const [loading, setLoading] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  const [apiOnline, setApiOnline] = React.useState<boolean | null>(null);

  const primarySecret = secrets[0] ?? null;
  const isPassword = config.format === "password";
  const isUuid = config.format === "uuid4";
  const supportsCharFilters =
    config.format === "password" || config.format === "alphanumeric";

  const activeClassCount =
    Number(config.include_uppercase) +
    Number(config.include_lowercase) +
    Number(config.include_digits) +
    Number(config.include_special);

  const pushHistory = React.useCallback((items: SecretItem[]) => {
    const now = formatTime(new Date());
    setHistory((prev) => {
      const additions = items.slice(0, 3).map((item) => ({
        id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
        item,
        createdAt: now,
      }));
      return [...additions, ...prev].slice(0, 8);
    });
  }, []);

  const generateFromConfig = React.useCallback(
    async (nextConfig: SecretGenerateRequest) => {
      setLoading(true);
      setError(null);

      try {
        const res = await fetch("/api/secrets/generate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(nextConfig),
          cache: "no-store",
        });

        const payload = (await res.json().catch(() => null)) as
          | (SecretGenerateResponse & { detail?: string; error?: string })
          | null;

        if (!res.ok) {
          if (res.status === 429) {
            setError(
              "Rate limit reached. Please wait a moment before generating again.",
            );
          } else {
            setError(
              payload?.detail ??
                payload?.error ??
                "Failed to generate secret from backend.",
            );
          }
          setApiOnline(res.status !== 502 && res.status !== 503);
          return;
        }

        if (payload?.secrets) {
          setSecrets(payload.secrets);
          setApiOnline(true);
          pushHistory(payload.secrets);
        }
      } catch {
        setApiOnline(false);
        setError("Cannot reach the API backend. Ensure FastAPI is running.");
      } finally {
        setLoading(false);
      }
    },
    [pushHistory],
  );

  const generateFromPreset = React.useCallback(
    async (preset: PresetInfo) => {
      setActivePreset(preset.name);
      setLoading(true);
      setError(null);

      try {
        const res = await fetch(
          `/api/secrets/presets/${encodeURIComponent(preset.name)}?count=${config.count}`,
          {
            method: "POST",
            cache: "no-store",
          },
        );

        const payload = (await res.json().catch(() => null)) as
          | (SecretGenerateResponse & { detail?: string; error?: string })
          | null;

        if (!res.ok) {
          setError(
            res.status === 429
              ? "Rate limit reached. Please wait a moment before generating again."
              : (payload?.detail ??
                payload?.error ??
                "Failed to generate preset secret."),
          );
          return;
        }

        if (payload?.secrets) {
          setSecrets(payload.secrets);
          setApiOnline(true);
          setConfig((prev) => ({
            ...prev,
            format: preset.format,
            length: preset.length,
            prefix: preset.prefix,
          }));
          pushHistory(payload.secrets);
        }
      } catch {
        setApiOnline(false);
        setError("Cannot reach the API backend.");
      } finally {
        setLoading(false);
      }
    },
    [config.count, pushHistory],
  );

  // Initial load: health check, presets, and first secret.
  React.useEffect(() => {
    let cancelled = false;

    async function init() {
      try {
        const [healthRes, presetsRes] = await Promise.all([
          fetch("/api/health", { cache: "no-store" }),
          fetch("/api/secrets/presets", { cache: "no-store" }),
        ]);

        if (!cancelled) {
          setApiOnline(healthRes.ok);
          if (presetsRes.ok) {
            const data = (await presetsRes.json()) as PresetListResponse;
            setPresets(data.presets ?? []);
          }
        }
      } catch {
        if (!cancelled) setApiOnline(false);
      }

      if (!cancelled) {
        await generateFromConfig(DEFAULT_CONFIG);
      }
    }

    void init();
    return () => {
      cancelled = true;
    };
  }, [generateFromConfig]);

  const handleCopy = React.useCallback(
    async (text: string, id: string, label = "Copied to clipboard") => {
      try {
        await navigator.clipboard.writeText(text);
        setCopiedId(id);
        toast.success(label);
        window.setTimeout(() => {
          setCopiedId((curr) => (curr === id ? null : curr));
        }, 1600);
      } catch {
        toast.error("Clipboard access denied.");
      }
    },
    [],
  );

  const handleCopyAll = React.useCallback(async () => {
    if (secrets.length === 0) return;
    const text = secrets
      .map((item, idx) => formatForCopy(item.value, copyMode, idx))
      .join("\n");
    await handleCopy(
      text,
      "copy-all",
      secrets.length > 1
        ? `Copied ${secrets.length} secrets`
        : "Copied to clipboard",
    );
  }, [copyMode, handleCopy, secrets]);

  const handleDownloadEnv = React.useCallback(() => {
    if (secrets.length === 0) return;
    const content =
      secrets
        .map((item, idx) => formatForCopy(item.value, "env", idx))
        .join("\n") + "\n";
    const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "secrets.env";
    link.click();
    URL.revokeObjectURL(url);
    toast.success("Downloaded secrets.env");
  }, [secrets]);

  // Keyboard shortcuts: R = regenerate, C = copy primary secret.
  React.useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      const target = event.target as HTMLElement | null;
      if (
        target &&
        (target.tagName === "INPUT" ||
          target.tagName === "TEXTAREA" ||
          target.isContentEditable)
      ) {
        return;
      }
      if (event.metaKey || event.ctrlKey || event.altKey) return;

      const key = event.key.toLowerCase();
      if (key === "r") {
        event.preventDefault();
        void generateFromConfig(config);
      } else if (key === "c" && primarySecret) {
        event.preventDefault();
        void handleCopy(
          formatForCopy(primarySecret.value, copyMode, 0),
          "primary-0",
        );
      }
    }

    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [config, copyMode, generateFromConfig, handleCopy, primarySecret]);

  const updateConfig = <K extends keyof SecretGenerateRequest>(
    key: K,
    value: SecretGenerateRequest[K],
  ) => {
    setActivePreset(null);
    setConfig((prev) => ({ ...prev, [key]: value }));
  };

  const strengthMeta = primarySecret
    ? STRENGTH_META[primarySecret.strength]
    : null;
  const entropyPercent = primarySecret
    ? Math.min(100, Math.round((primarySecret.entropy_bits / 256) * 100))
    : 0;

  return (
    <div className="min-h-dvh bg-background text-foreground">
      <div className="mx-auto flex w-full max-w-3xl flex-col gap-6 px-4 py-8 sm:px-6 sm:py-12">
        {/* Minimal Header */}
        <header className="flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="flex size-8 items-center justify-center rounded-lg border border-border bg-card shadow-xs">
              <KeyRound className="size-4 text-foreground" />
            </div>
            <div>
              <h1 className="text-sm font-semibold tracking-tight leading-none">
                Secret Studio
              </h1>
              <p className="mt-1 text-xs text-muted-foreground leading-none">
                CSPRNG server secret generator
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <div
              className="flex items-center gap-1.5 rounded-full border border-border bg-card px-2.5 py-1 text-[11px] font-medium text-muted-foreground"
              title="FastAPI backend status"
            >
              <span
                className={cn(
                  "size-1.5 rounded-full",
                  apiOnline === true && "bg-emerald-500",
                  apiOnline === false && "bg-red-500",
                  apiOnline === null && "bg-muted-foreground/50 animate-pulse",
                )}
              />
              {apiOnline === true
                ? "API connected"
                : apiOnline === false
                  ? "API offline"
                  : "Connecting"}
            </div>
            <ThemeToggle />
          </div>
        </header>

        {/* Presets Bar */}
        {presets.length > 0 && (
          <nav
            aria-label="Secret presets"
            className="flex items-center gap-1.5 overflow-x-auto pb-0.5"
          >
            {presets.map((preset) => {
              const active = activePreset === preset.name;
              return (
                <Tooltip key={preset.name}>
                  <TooltipTrigger asChild>
                    <button
                      type="button"
                      onClick={() => void generateFromPreset(preset)}
                      disabled={loading}
                      className={cn(
                        "inline-flex h-8 shrink-0 cursor-pointer items-center rounded-md border px-3 text-xs font-medium transition-colors disabled:opacity-50",
                        active
                          ? "border-primary bg-primary text-primary-foreground"
                          : "border-border bg-card text-muted-foreground hover:bg-accent hover:text-foreground",
                      )}
                    >
                      {PRESET_LABELS[preset.name] ?? preset.name}
                    </button>
                  </TooltipTrigger>
                  <TooltipContent>{preset.description}</TooltipContent>
                </Tooltip>
              );
            })}
          </nav>
        )}

        {/* Error Alert */}
        {error && (
          <div
            role="alert"
            className="flex items-center gap-2.5 rounded-lg border border-red-500/30 bg-red-500/10 px-3.5 py-2.5 text-xs text-red-700 dark:text-red-400"
          >
            <AlertCircle className="size-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {/* Primary Output Surface */}
        <section className="overflow-hidden rounded-xl border border-border bg-card shadow-xs">
          {/* Output Toolbar */}
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border/70 px-4 py-2.5">
            <div className="flex items-center gap-2">
              {primarySecret && strengthMeta ? (
                <>
                  <Badge variant={strengthMeta.variant}>
                    {strengthMeta.label}
                  </Badge>
                  <span className="font-mono text-xs text-muted-foreground tabular-nums">
                    {primarySecret.entropy_bits.toFixed(1)} bits
                  </span>
                  <span className="text-border">·</span>
                  <span className="font-mono text-xs text-muted-foreground tabular-nums">
                    {primarySecret.length} chars
                  </span>
                </>
              ) : (
                <span className="text-xs text-muted-foreground">
                  Ready to generate
                </span>
              )}
            </div>

            <div className="flex items-center gap-1 rounded-md border border-border bg-muted/50 p-0.5">
              {(["raw", "env", "export"] as const).map((mode) => (
                <button
                  key={mode}
                  type="button"
                  onClick={() => setCopyMode(mode)}
                  className={cn(
                    "cursor-pointer rounded px-2 py-0.5 text-[11px] font-medium transition-colors",
                    copyMode === mode
                      ? "bg-background text-foreground shadow-xs"
                      : "text-muted-foreground hover:text-foreground",
                  )}
                >
                  {mode === "raw" ? "Raw" : mode === "env" ? ".env" : "export"}
                </button>
              ))}
            </div>
          </div>

          {/* Generated Secret List */}
          <div className="divide-y divide-border/60">
            {secrets.length === 0 ? (
              <div className="flex h-24 items-center justify-center px-5 text-sm text-muted-foreground">
                {loading ? "Generating…" : "No secret generated yet."}
              </div>
            ) : (
              secrets.map((item, idx) => {
                const display = revealed
                  ? formatForCopy(item.value, copyMode, idx)
                  : maskSecret(item.value);
                const copyKey = `primary-${idx}`;
                const isCopied = copiedId === copyKey;
                return (
                  <div
                    key={`${idx}-${item.value.slice(0, 8)}`}
                    className="group flex items-start justify-between gap-3 px-4 py-4 sm:px-5"
                  >
                    <code className="flex-1 break-all font-mono text-[14px] leading-relaxed tracking-tight text-foreground sm:text-[15px]">
                      {display}
                    </code>
                    <Tooltip>
                      <TooltipTrigger asChild>
                        <Button
                          variant="ghost"
                          size="icon-sm"
                          aria-label="Copy secret"
                          onClick={() =>
                            void handleCopy(
                              formatForCopy(item.value, copyMode, idx),
                              copyKey,
                            )
                          }
                          className="mt-0.5 shrink-0 text-muted-foreground hover:text-foreground"
                        >
                          {isCopied ? (
                            <Check className="size-4 text-emerald-500" />
                          ) : (
                            <Copy className="size-4" />
                          )}
                        </Button>
                      </TooltipTrigger>
                      <TooltipContent>Copy</TooltipContent>
                    </Tooltip>
                  </div>
                );
              })
            )}
          </div>

          {/* Thin Entropy Bar */}
          <div className="h-0.5 w-full bg-muted">
            <div
              className={cn(
                "h-full transition-all duration-300",
                strengthMeta?.barClass ?? "bg-transparent",
              )}
              style={{ width: `${entropyPercent}%` }}
            />
          </div>

          {/* Action Footer */}
          <div className="flex flex-wrap items-center justify-between gap-2 bg-muted/30 px-4 py-2.5 sm:px-5">
            <div className="flex items-center gap-1.5">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setRevealed((prev) => !prev)}
              >
                {revealed ? (
                  <EyeOff className="size-3.5" />
                ) : (
                  <Eye className="size-3.5" />
                )}
                {revealed ? "Hide" : "Reveal"}
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={handleDownloadEnv}
                disabled={secrets.length === 0}
              >
                <Download className="size-3.5" />
                .env
              </Button>
            </div>

            <div className="flex items-center gap-2">
              <Button
                variant="secondary"
                size="sm"
                onClick={() => void handleCopyAll()}
                disabled={secrets.length === 0}
              >
                {copiedId === "copy-all" ? (
                  <Check className="size-3.5 text-emerald-500" />
                ) : (
                  <Copy className="size-3.5" />
                )}
                {secrets.length > 1 ? `Copy all (${secrets.length})` : "Copy"}
              </Button>
              <Button
                size="sm"
                onClick={() => void generateFromConfig(config)}
                disabled={loading}
              >
                <RefreshCw
                  className={cn("size-3.5", loading && "animate-spin")}
                />
                Generate
              </Button>
            </div>
          </div>
        </section>

        {/* Configuration Panel */}
        <section className="rounded-xl border border-border bg-card p-4 shadow-xs sm:p-5">
          <div className="grid gap-5 sm:grid-cols-2">
            {/* Format */}
            <div className="space-y-2">
              <Label htmlFor="secret-format">Format</Label>
              <Select
                value={config.format}
                onValueChange={(value) =>
                  updateConfig("format", value as SecretFormat)
                }
              >
                <SelectTrigger id="secret-format">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {(Object.keys(FORMAT_META) as SecretFormat[]).map((fmt) => (
                    <SelectItem key={fmt} value={fmt}>
                      <span className="font-medium">
                        {FORMAT_META[fmt].label}
                      </span>
                      <span className="ml-2 text-xs text-muted-foreground">
                        {FORMAT_META[fmt].hint}
                      </span>
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            {/* Count */}
            <div className="space-y-2">
              <Label htmlFor="secret-count">Batch count</Label>
              <Input
                id="secret-count"
                type="number"
                min={1}
                max={25}
                value={config.count}
                onChange={(e) => {
                  const n = Math.min(
                    25,
                    Math.max(1, Number(e.target.value) || 1),
                  );
                  updateConfig("count", n);
                }}
                className="font-mono tabular-nums"
              />
            </div>

            {/* Length Slider */}
            <div className="space-y-3 sm:col-span-2">
              <div className="flex items-center justify-between">
                <Label htmlFor="secret-length">Length</Label>
                <span className="font-mono text-xs font-medium text-foreground tabular-nums">
                  {isUuid ? "36 (fixed UUID v4)" : `${config.length} chars`}
                </span>
              </div>
              <Slider
                id="secret-length"
                min={12}
                max={128}
                step={1}
                disabled={isUuid}
                value={[Math.min(config.length, 128)]}
                onValueChange={([val]) => updateConfig("length", val)}
              />
              <div className="flex items-center justify-between text-[11px] text-muted-foreground font-mono">
                <span>12</span>
                <span>32</span>
                <span>64</span>
                <span>128</span>
              </div>
            </div>

            {/* Prefix */}
            <div className="space-y-2">
              <Label htmlFor="secret-prefix">Prefix (optional)</Label>
              <Input
                id="secret-prefix"
                placeholder="sk_live_"
                maxLength={32}
                value={config.prefix}
                onChange={(e) =>
                  updateConfig(
                    "prefix",
                    e.target.value.replace(/[^a-zA-Z0-9_-]/g, ""),
                  )
                }
                className="font-mono text-xs"
              />
            </div>

            {/* Exclude custom chars */}
            <div className="space-y-2">
              <Label htmlFor="exclude-chars">Exclude characters</Label>
              <Input
                id="exclude-chars"
                placeholder="@#$"
                maxLength={64}
                disabled={!supportsCharFilters}
                value={config.exclude_chars}
                onChange={(e) => updateConfig("exclude_chars", e.target.value)}
                className="font-mono text-xs"
              />
            </div>
          </div>

          {supportsCharFilters && (
            <>
              <Separator className="my-5" />
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                {isPassword && (
                  <>
                    <ToggleRow
                      id="opt-upper"
                      label="Uppercase"
                      hint="A–Z"
                      checked={config.include_uppercase}
                      disabled={
                        config.include_uppercase && activeClassCount <= 1
                      }
                      onCheckedChange={(v) =>
                        updateConfig("include_uppercase", v)
                      }
                    />
                    <ToggleRow
                      id="opt-lower"
                      label="Lowercase"
                      hint="a–z"
                      checked={config.include_lowercase}
                      disabled={
                        config.include_lowercase && activeClassCount <= 1
                      }
                      onCheckedChange={(v) =>
                        updateConfig("include_lowercase", v)
                      }
                    />
                    <ToggleRow
                      id="opt-digits"
                      label="Numbers"
                      hint="0–9"
                      checked={config.include_digits}
                      disabled={config.include_digits && activeClassCount <= 1}
                      onCheckedChange={(v) => updateConfig("include_digits", v)}
                    />
                    <ToggleRow
                      id="opt-special"
                      label="Special characters"
                      hint="!@#$%^&*"
                      checked={config.include_special}
                      disabled={config.include_special && activeClassCount <= 1}
                      onCheckedChange={(v) =>
                        updateConfig("include_special", v)
                      }
                    />
                  </>
                )}
                <ToggleRow
                  id="opt-ambiguous"
                  label="Exclude ambiguous"
                  hint="0 O 1 l I"
                  checked={config.exclude_ambiguous}
                  onCheckedChange={(v) => updateConfig("exclude_ambiguous", v)}
                />
              </div>
            </>
          )}
        </section>

        {/* Ephemeral In-Memory Session History */}
        {history.length > 0 && (
          <section className="space-y-2.5">
            <div className="flex items-center justify-between px-1">
              <div className="flex items-center gap-2">
                <h2 className="text-xs font-medium text-muted-foreground">
                  Session history
                </h2>
                <span className="text-[11px] text-muted-foreground/70">
                  In memory only
                </span>
              </div>
              <Button
                variant="ghost"
                size="sm"
                className="h-7 px-2 text-xs text-muted-foreground"
                onClick={() => setHistory([])}
              >
                <Trash2 className="size-3" />
                Clear
              </Button>
            </div>

            <div className="divide-y divide-border/70 rounded-xl border border-border bg-card/60">
              {history.map((entry) => {
                const isCopied = copiedId === entry.id;
                return (
                  <div
                    key={entry.id}
                    className="flex items-center justify-between gap-3 px-4 py-2.5"
                  >
                    <code className="min-w-0 flex-1 truncate font-mono text-xs text-muted-foreground">
                      {revealed ? entry.item.value : maskSecret(entry.item.value)}
                    </code>
                    <div className="flex shrink-0 items-center gap-2">
                      <span className="hidden text-[11px] text-muted-foreground/70 font-mono sm:inline">
                        {FORMAT_META[entry.item.format].label}
                      </span>
                      <span className="text-[11px] text-muted-foreground/60 font-mono tabular-nums">
                        {entry.createdAt}
                      </span>
                      <Button
                        variant="ghost"
                        size="icon-sm"
                        className="size-7 text-muted-foreground hover:text-foreground"
                        aria-label="Copy history secret"
                        onClick={() =>
                          void handleCopy(entry.item.value, entry.id)
                        }
                      >
                        {isCopied ? (
                          <Check className="size-3.5 text-emerald-500" />
                        ) : (
                          <Copy className="size-3.5" />
                        )}
                      </Button>
                    </div>
                  </div>
                );
              })}
            </div>
          </section>
        )}

        {/* Subtle Footer */}
        <footer className="flex flex-wrap items-center justify-between gap-2 px-1 pt-2 text-[11px] text-muted-foreground">
          <span>
            Press{" "}
            <kbd className="rounded border border-border bg-muted px-1.5 py-0.5 font-mono text-[10px] text-foreground">
              R
            </kbd>{" "}
            to generate ·{" "}
            <kbd className="rounded border border-border bg-muted px-1.5 py-0.5 font-mono text-[10px] text-foreground">
              C
            </kbd>{" "}
            to copy
          </span>
          <span>Generated server-side · never stored</span>
        </footer>
      </div>
    </div>
  );
}

interface ToggleRowProps {
  id: string;
  label: string;
  hint: string;
  checked: boolean;
  disabled?: boolean;
  onCheckedChange: (checked: boolean) => void;
}

function ToggleRow({
  id,
  label,
  hint,
  checked,
  disabled,
  onCheckedChange,
}: ToggleRowProps) {
  return (
    <div className="flex items-center justify-between gap-3 rounded-lg border border-border/60 bg-background/50 px-3 py-2.5">
      <div className="flex flex-col gap-0.5">
        <Label htmlFor={id} className="cursor-pointer text-xs text-foreground">
          {label}
        </Label>
        <span className="font-mono text-[11px] text-muted-foreground">
          {hint}
        </span>
      </div>
      <Switch
        id={id}
        checked={checked}
        disabled={disabled}
        onCheckedChange={onCheckedChange}
      />
    </div>
  );
}
