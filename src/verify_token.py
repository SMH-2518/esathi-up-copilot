"""Stateless HMAC-SHA256 verification signer & validator for e-District QR badges (Zero PII)."""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from typing import Dict
from urllib.parse import urlencode


_LOCAL_SIGNING_SECRET = secrets.token_hex(32)


class MissingSigningSecret(RuntimeError):
    pass


def _configured_secret() -> str:
    for name in ("VERIFY_HMAC_SECRET", "ESATHI_VERIFY_SECRET", "VERIFY_SIGNING_SECRET"):
        value = os.getenv(name, "").strip()
        if value:
            return value
    return ""


def verify_secret_configured() -> bool:
    return bool(_configured_secret())


def _get_verify_secret() -> str:
    configured = _configured_secret()
    if configured:
        # Preserve signatures issued with an explicitly configured signing key.
        return hashlib.sha256(f"esathi-verify:{configured}".encode("utf-8")).hexdigest()
    if os.getenv("RENDER", "").lower() == "true" or os.getenv("ESATHI_ENV", "").lower() == "production":
        raise MissingSigningSecret("Signing secret not configured on server (set VERIFY_HMAC_SECRET)")
    return _LOCAL_SIGNING_SECRET


def compute_verify_signature(
    tracking_id: str,
    scheme: str,
    score: int | str,
    status: str,
) -> str:
    """Compute a 16-char hex HMAC-SHA256 digest over non-PII verification fields."""
    payload = f"{tracking_id}|{scheme}|{score}|{status}"
    digest = hmac.new(
        _get_verify_secret().encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return digest[:16]


def verify_signature(
    tracking_id: str,
    scheme: str,
    score: int | str,
    status: str,
    sig: str,
) -> bool:
    """Constant-time validation of stateless QR verification signature."""
    if not tracking_id or not sig:
        return False
    try:
        expected = compute_verify_signature(tracking_id, scheme, score, status)
    except RuntimeError:
        return False
    return hmac.compare_digest(str(sig).strip().lower(), expected.lower())


def build_verify_url(
    tracking_id: str,
    scheme: str,
    score: int | str,
    status: str,
    base_url: str | None = None,
) -> str:
    """Build a zero-PII signed verification URL suitable for QR embedding."""
    sig = compute_verify_signature(tracking_id, scheme, score, status)
    params: Dict[str, str] = {
        "tracking_id": str(tracking_id),
        "scheme": str(scheme),
        "score": str(score),
        "status": str(status),
        "sig": sig,
    }
    clean_base = ("https://esathi-up-copilot.vercel.app" if base_url is None else base_url).rstrip("/")
    return f"{clean_base}/verify?{urlencode(params)}"
