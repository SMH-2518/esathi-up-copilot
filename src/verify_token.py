"""Stateless HMAC-SHA256 verification signer & validator for e-District QR badges (Zero PII)."""

from __future__ import annotations

import hashlib
import hmac
import os
from typing import Dict
from urllib.parse import urlencode


def _get_verify_secret() -> str:
    """Derive a stable HMAC secret from environment without exposing API keys."""
    for env_key in ("VERIFY_HMAC_SECRET", "SESSION_SECRET", "GEMINI_API_KEY", "GROQ_API_KEY"):
        val = (os.environ.get(env_key) or "").strip()
        if val:
            return hashlib.sha256(f"esathi-verify:{val}".encode("utf-8")).hexdigest()
    return "esathi-up-copilot-stateless-verify-v1"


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
    expected = compute_verify_signature(tracking_id, scheme, score, status)
    return hmac.compare_digest(str(sig).strip().lower(), expected.lower())


def build_verify_url(
    tracking_id: str,
    scheme: str,
    score: int | str,
    status: str,
    base_url: str = "https://esathi-up-copilot.vercel.app",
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
    clean_base = base_url.rstrip("/")
    return f"{clean_base}/verify?{urlencode(params)}"
