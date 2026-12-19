"""Fail-closed authentication for private BFF-to-FastAPI identity calls.

This authenticates the calling service only. It does not authenticate an end
user or replace OIDC state, browser-binding, MFA, or authorization checks.
"""

from __future__ import annotations

import base64
import binascii
import hmac
import os
import re
from pathlib import Path

from fastapi import Header, HTTPException, status

_DEFAULT_SECRET_FILE = "/run/secrets/vdr_bff_shared_secret"
_TOKEN_PATTERN = re.compile(r"^[A-Za-z0-9_-]{43}$")


def _is_canonical_32_byte_token(value: str) -> bool:
    if not _TOKEN_PATTERN.fullmatch(value):
        return False
    try:
        decoded = base64.urlsafe_b64decode(value + "=")
    except (ValueError, binascii.Error):
        return False
    return len(decoded) == 32 and base64.urlsafe_b64encode(decoded).rstrip(b"=").decode("ascii") == value


def _read_expected_token() -> str:
    secret_file = os.environ.get("VDR_BFF_SHARED_SECRET_FILE", _DEFAULT_SECRET_FILE)
    try:
        raw = Path(secret_file).read_text(encoding="ascii")
    except (OSError, UnicodeError):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="bff_service_auth_unavailable",
        ) from None

    # Permit one final LF or CRLF from a text-file secret; reject other whitespace.
    token = raw.removesuffix("\n").removesuffix("\r")
    if not _is_canonical_32_byte_token(token):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="bff_service_auth_unavailable",
        )
    return token


def require_bff_service(authorization: str | None = Header(default=None)) -> None:
    """FastAPI dependency for internal routes that must be callable by the BFF."""
    expected = _read_expected_token()
    if authorization is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="bff_service_auth_required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    scheme, separator, supplied = authorization.partition(" ")
    if not separator or scheme.casefold() != "bearer" or not _is_canonical_32_byte_token(supplied):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="bff_service_auth_required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not hmac.compare_digest(supplied, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="bff_service_auth_required",
            headers={"WWW-Authenticate": "Bearer"},
        )
