import { NextResponse } from "next/server";

import {
  buildProxyHeaders,
  getBackendBaseUrl,
  NO_STORE_HEADERS,
} from "@/lib/backend";

export const dynamic = "force-dynamic";

export async function GET(request: Request) {
  try {
    const upstream = await fetch(`${getBackendBaseUrl()}/health`, {
      headers: buildProxyHeaders(request),
      cache: "no-store",
    });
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
      { status: "unreachable" },
      { status: 503, headers: NO_STORE_HEADERS },
    );
  }
}
