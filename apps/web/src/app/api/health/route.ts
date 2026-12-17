import { NextResponse } from "next/server";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

/**
 * Same-origin server-side proxy to FastAPI. The browser never receives or calls
 * the API's internal URL. This is a development scaffold, not an auth proxy.
 */
export async function GET() {
  const apiBaseUrl = process.env.API_BASE_URL ?? "http://127.0.0.1:8000";

  try {
    const upstream = await fetch(`${apiBaseUrl.replace(/\/$/, "")}/health`, {
      cache: "no-store",
      signal: AbortSignal.timeout(2500),
    });
    const body = await upstream.json();
    return NextResponse.json(body, { status: upstream.status });
  } catch {
    return NextResponse.json(
      { status: "unavailable", service: "vdr-api", message: "API is not responding" },
      { status: 503 },
    );
  }
}
