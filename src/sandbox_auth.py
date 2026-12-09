"""Short-lived, purpose-bound sandbox grants. No third-party identity service or database."""

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
import jwt
from pydantic import BaseModel, ConfigDict, Field

from src.family_id import get_family_record
from src.verify_token import _get_verify_secret

router = APIRouter(prefix="/api/auth")
OTP = "482910"
ROSTER = "family_roster"
DOCS = {"id_card", "caste_cert", "income_cert", "bank_passbook"}
Identifier = Annotated[str, Field(min_length=1, max_length=80)]
Token = Annotated[str, Field(max_length=2400)]
Purpose = Literal["family_otp", "digilocker"]
TX_COOKIE = "esathi_auth_transaction"


def encoded(raw):
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def digest(text):
    return encoded(hashlib.sha256(text.encode()).digest())


def signature(kind, body):
    return encoded(hmac.digest(_get_verify_secret().encode(), f"sandbox-v1:{kind}:{body}".encode(), "sha256"))


def seal(kind, claims, ttl):
    if kind == "grant":
        now = int(time.time())
        return jwt.encode({**claims, "sub": claims["family_id"], "iat": now, "exp": now + ttl,
                           "iss": "esathi-sandbox", "aud": "esathi-citizen", "jti": secrets.token_urlsafe(18)},
                          signature("jwt-key", "access-v1"), algorithm="HS256")
    body = encoded(json.dumps({**claims, "exp": int(time.time()) + ttl}, separators=(",", ":")).encode())
    return body + "." + signature(kind, body)


def unseal(kind, token):
    if kind == "grant":
        try:
            return jwt.decode(token, signature("jwt-key", "access-v1"), algorithms=["HS256"],
                              audience="esathi-citizen", issuer="esathi-sandbox",
                              options={"require": ["sub", "iat", "exp", "jti", "family_id", "purpose", "scopes"]})
        except jwt.InvalidTokenError:
            raise HTTPException(400, "Verify your household again.") from None
    try:
        body, sig = (token or "").split(".")
        if not hmac.compare_digest(sig, signature(kind, body)):
            raise ValueError
        claims = json.loads(base64.urlsafe_b64decode(body + "==="))
        if claims["exp"] <= time.time():
            raise ValueError
        return claims
    except (ValueError, KeyError, TypeError, UnicodeError):
        raise HTTPException(400, "Invalid or expired sandbox authorization.") from None


class Inputs(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Start(Inputs):
    family_id: Identifier
    member_id: Identifier | None = None
    purpose: Purpose
    code_challenge: Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{43}$")] | None = None


class Approve(Inputs):
    state: Token
    challenge_nonce: Identifier
    otp: Annotated[str, Field(max_length=12)]
    consented_docs: list[Identifier] = Field(default_factory=list, max_length=5)


class Exchange(Inputs):
    state: Token
    auth_code: Token
    family_id: Identifier
    consented_docs: list[Identifier] = Field(default_factory=list, max_length=5)
    code_verifier: Annotated[str, Field(pattern=r"^[A-Za-z0-9._~-]{43,128}$")] | None = None


def transaction(request, state):
    claims = unseal("state", state)
    binding = request.cookies.get(TX_COOKIE, "")
    if not hmac.compare_digest(digest(binding), claims["browser"]):
        raise HTTPException(400, "Start this authorization again in the same browser.")
    return claims, binding


def set_cookie(response, request, name, value, ttl, path):
    response.set_cookie(name, value, max_age=ttl, httponly=True, samesite="strict",
                        secure=request.url.scheme == "https" or os.getenv("RENDER") == "true" or
                               os.getenv("ESATHI_ENV") == "production", path=path)


async def require_signer():
    _get_verify_secret()


@router.post("/sandbox-init", dependencies=[Depends(require_signer)])
async def sandbox_init(req: Start | Approve, request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    if isinstance(req, Approve):
        claims, _ = transaction(request, req.state)
        scopes = sorted(set(req.consented_docs))
        allowed = {ROSTER} if claims["purpose"] == "family_otp" else DOCS
        if req.challenge_nonce != claims["nonce"] or not hmac.compare_digest(req.otp.encode(), OTP.encode()):
            raise HTTPException(400, "Incorrect sandbox OTP or challenge.")
        if not scopes or not set(scopes) <= allowed:
            raise HTTPException(400, "Select at least one permitted consent scope.")
        return {"auth_code": seal("code", {"tx": digest(req.state), "scopes": scopes}, 90)}

    family = get_family_record(req.family_id)
    if not family or (req.member_id and not any(m["member_id"] == req.member_id for m in family["members"])):
        raise HTTPException(400, "Unknown sandbox household or member.")
    if req.purpose == "digilocker" and not req.member_id:
        raise HTTPException(400, "Select the household member first.")
    binding, nonce = secrets.token_urlsafe(32), secrets.token_urlsafe(18)
    state = seal("state", {"family_id": req.family_id, "member_id": req.member_id, "purpose": req.purpose,
                           "nonce": nonce, "browser": digest(binding),
                           "challenge": req.code_challenge or digest(binding)}, 180)
    set_cookie(response, request, TX_COOKIE, binding, 180, "/api/auth")
    return {"mode": "sandbox", "state": state, "challenge_nonce": nonce, "sandbox_otp_hint": OTP}


@router.post("/sandbox-exchange", dependencies=[Depends(require_signer)])
async def sandbox_exchange(req: Exchange, request: Request, response: Response):
    state, binding = transaction(request, req.state)
    code = unseal("code", req.auth_code)
    scopes = sorted(set(req.consented_docs))
    if (code["tx"] != digest(req.state) or state["family_id"] != req.family_id or
            not scopes or scopes != code["scopes"] or digest(req.code_verifier or binding) != state["challenge"]):
        raise HTTPException(400, "The code, consent scopes or PKCE proof did not match.")
    grant = {key: state[key] for key in ("family_id", "member_id", "purpose")}
    token = seal("grant", {**grant, "scopes": scopes}, 600)
    response.delete_cookie(TX_COOKIE, path="/api/auth")
    if state["purpose"] == "family_otp":
        response.delete_cookie("esathi_digilocker", path="/api")
        response.delete_cookie("copilot_consent", path="/api")
    response.headers["Cache-Control"] = "no-store"
    set_cookie(response, request, "esathi_" + state["purpose"], token, 600, "/api")
    return {"authorized": True, "consent_token": token, "verified_scopes": scopes}


@router.post("/sandbox-signout")
async def sandbox_signout(request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    response.delete_cookie(TX_COOKIE, path="/api/auth")
    for name in ("esathi_family_otp", "esathi_digilocker", "copilot_consent"):
        response.delete_cookie(name, path="/api")
    for name in request.cookies:
        if name.startswith("esathi_chat_"):
            response.delete_cookie(name, path="/api")
    return {"signed_out": True}


def grant_for(request, purpose, family_id, member_id=None, token=None):
    value = token or request.cookies.get("esathi_" + purpose)
    if not value:
        return None
    try:
        grant = unseal("grant", value)
    except HTTPException:
        return None
    if (grant["family_id"], grant["purpose"], grant["member_id"]) != (family_id, purpose, member_id):
        return None
    return grant["scopes"]
