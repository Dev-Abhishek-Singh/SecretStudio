import { NextResponse } from "next/server";

import {
  buildProxyHeaders,
  getBackendBaseUrl,
  NO_STORE_HEADERS,
} from "@/lib/backend";

export const dynamic = "force-dynamic";

export async function GET(request: Request) {
  try {
    const upstream = await fetch(
      `${getBackendBaseUrl()}/api/v1/secrets/presets`,
      {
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
      { detail: "Unable to load presets from backend." },
      { status: 502, headers: NO_STORE_HEADERS },
    );
  }
}
