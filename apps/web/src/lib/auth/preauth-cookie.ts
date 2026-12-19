import "server-only";

import { randomBytes } from "node:crypto";
import type { NextRequest, NextResponse } from "next/server";

/** Opaque, unauthenticated browser binding used only to bind OIDC transactions. */
export const PREAUTH_BINDING_COOKIE_NAME = "__Host-vdr-preauth";
export const PREAUTH_BINDING_MAX_AGE_SECONDS = 15 * 60;

const BINDING_BYTES = 32;
const BINDING_PATTERN = /^[A-Za-z0-9_-]{43}$/;

/** Read a syntactically valid binding in server-side route code only. */
export function readPreAuthBinding(request: NextRequest): string | null {
  const value = request.cookies.get(PREAUTH_BINDING_COOKIE_NAME)?.value;
  return isValidPreAuthBinding(value) ? value : null;
}

/**
 * Preserve an existing valid binding so repeated bootstrap calls do not break
 * outstanding transactions; replace only absent or malformed cookie values.
 * The returned secret must stay server-side and must never be logged or sent
 * in a response body.
 */
export function ensurePreAuthBindingCookie(
  request: NextRequest,
  response: NextResponse,
): string {
  const binding = readPreAuthBinding(request) ?? randomBytes(BINDING_BYTES).toString("base64url");

  response.cookies.set(PREAUTH_BINDING_COOKIE_NAME, binding, {
    httpOnly: true,
    secure: true,
    sameSite: "lax",
    path: "/",
    maxAge: PREAUTH_BINDING_MAX_AGE_SECONDS,
    // Intentionally omit Domain: __Host- cookies must be host-only.
  });

  return binding;
}

function isValidPreAuthBinding(value: string | undefined): value is string {
  if (!value || !BINDING_PATTERN.test(value)) return false;

  const decoded = Buffer.from(value, "base64url");
  return decoded.length === BINDING_BYTES && decoded.toString("base64url") === value;
}
