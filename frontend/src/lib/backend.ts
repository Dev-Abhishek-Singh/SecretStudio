/**
 * Server-side helper to forward requests from Next.js Route Handlers to the
 * FastAPI backend while preserving the real client IP headers.
 */
export function getBackendBaseUrl(): string {
  return (process.env.BACKEND_URL ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
}

export function buildProxyHeaders(request: Request): Headers {
  const headers = new Headers({
    Accept: "application/json",
  });

  const contentType = request.headers.get("content-type");
  if (contentType) {
    headers.set("Content-Type", contentType);
  }

  const xff = request.headers.get("x-forwarded-for");
  if (xff) {
    headers.set("X-Forwarded-For", xff);
  }

  const realIp = request.headers.get("x-real-ip");
  if (realIp) {
    headers.set("X-Real-IP", realIp);
  }

  const requestId = request.headers.get("x-request-id");
  if (requestId) {
    headers.set("X-Request-ID", requestId);
  }

  return headers;
}

export const NO_STORE_HEADERS = {
  "Cache-Control": "no-store, no-cache, must-revalidate, private",
  Pragma: "no-cache",
} as const;
