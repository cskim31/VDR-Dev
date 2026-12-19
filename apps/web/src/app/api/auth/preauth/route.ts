import { NextRequest, NextResponse } from "next/server";
import { ensurePreAuthBindingCookie } from "@/lib/auth/preauth-cookie";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

/**
 * Establishes an opaque pre-auth browser binding. This is not a login, session,
 * authorization, or CSRF-validation endpoint; it never returns the binding.
 */
export async function POST(request: NextRequest) {
  const response = new NextResponse(null, {
    status: 204,
    headers: { "Cache-Control": "no-store" },
  });

  ensurePreAuthBindingCookie(request, response);
  return response;
}
