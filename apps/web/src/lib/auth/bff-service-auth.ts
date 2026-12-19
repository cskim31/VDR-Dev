import "server-only";

import { readFileSync } from "node:fs";

const DEFAULT_SECRET_FILE = "/run/secrets/vdr_bff_shared_secret";
const TOKEN_PATTERN = /^[A-Za-z0-9_-]{43}$/;

/**
 * Return the service credential header for server-to-server FastAPI calls.
 * Keep this module in server code; never expose the returned value to a browser.
 */
export function bffServiceAuthorizationHeader(): Readonly<{ Authorization: string }> {
  const secretFile = process.env.VDR_BFF_SHARED_SECRET_FILE ?? DEFAULT_SECRET_FILE;
  let token: string;
  try {
    const raw = readFileSync(secretFile, "ascii");
    token = raw.endsWith("\n") ? raw.slice(0, -1) : raw;
    if (token.endsWith("\r")) token = token.slice(0, -1);
  } catch {
    throw new Error("BFF service authentication is unavailable");
  }

  if (!isCanonicalToken(token)) {
    throw new Error("BFF service authentication is unavailable");
  }

  return { Authorization: `Bearer ${token}` };
}

function isCanonicalToken(value: string): boolean {
  if (!TOKEN_PATTERN.test(value)) return false;
  const decoded = Buffer.from(value, "base64url");
  return decoded.length === 32 && decoded.toString("base64url") === value;
}
