import { NextResponse } from "next/server";

import {
  buildProxyHeaders,
  getBackendBaseUrl,
  NO_STORE_HEADERS,
} from "@/lib/backend";

export const dynamic = "force-dynamic";

export async function POST(request: Request) {
  try {
    const body = await request.text();
    const upstream = await fetch(
      `${getBackendBaseUrl()}/api/v1/secrets/generate`,
      {
        method: "POST",
        headers: buildProxyHeaders(request),
        body,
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
      { detail: "Unable to reach the secret generator backend." },
      { status: 502, headers: NO_STORE_HEADERS },
    );
  }
}
