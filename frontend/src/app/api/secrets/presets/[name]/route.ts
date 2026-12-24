import { NextResponse } from "next/server";

import {
  buildProxyHeaders,
  getBackendBaseUrl,
  NO_STORE_HEADERS,
} from "@/lib/backend";

export const dynamic = "force-dynamic";

export async function POST(
  request: Request,
  context: { params: Promise<{ name: string }> },
) {
  const { name } = await context.params;
  const { searchParams } = new URL(request.url);
  const count = searchParams.get("count") ?? "1";

  try {
    const upstream = await fetch(
      `${getBackendBaseUrl()}/api/v1/secrets/presets/${encodeURIComponent(name)}?count=${encodeURIComponent(count)}`,
      {
        method: "POST",
        headers: buildProxyHeaders(request),
        cache: "no-store",
      },
    );

    const text = await upstream.text();
    return new NextResponse(text, {
      status: upstream.status,
      headers: {
        "Content-Type": "application/json",
        ...NO_STORE_HEADERS,
      },
    });
  } catch {
    return NextResponse.json(
      { detail: "Unable to generate secret from preset." },
      { status: 502, headers: NO_STORE_HEADERS },
    );
  }
}
