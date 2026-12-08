"""Consent-scoped, in-memory adapter for the UP DPI sandbox fixtures."""
from collections import OrderedDict
import asyncio
import base64
from datetime import date
import json
from pathlib import Path
import secrets
from time import monotonic, perf_counter
from typing import Annotated

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator

from src import audit_store
from src.extractor import IdentityDocData, IncomeCertData
from src.family_id import get_family_record, proactive_family_audit
from src.rule_engine import audit_citizen_application, income_certificate_current, load_schemes_config
from src.verify_token import build_verify_url
from src.sandbox_auth import grant_for
from src.pdf_generator import _generate_qr_code_bytes


FIXTURES = json.loads((Path(__file__).resolve().parents[1] / "data/copilot_sandbox_records.json").read_text("utf-8"))
ISSUERS = {"id_card": "Identity e-KYC", "caste_cert": "UP e-District",
           "income_cert": "UP e-District", "bank_passbook": "Bank of Baroda"}
DOC_ALIASES = {"identity_ekyc": "id_card", "edistrict_income_cert": "income_cert",
               "edistrict_caste_cert": "caste_cert"}
GRANT_TTL = 600
COOKIE = "copilot_consent"
_grants = OrderedDict()
Identifier = Annotated[str, Field(min_length=1, max_length=80)]


class ConsentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    family_id: Identifier
    member_id: Identifier
    consent_granted: bool = False

    @field_validator("consent_granted", mode="before")
    @classmethod
    def literal_true(cls, value):
        return value is True


class PreviewRequest(ConsentRequest):
    consented_docs: list[Identifier] = Field(default_factory=list, max_length=24)
    verified_session: bool = False


class PackRequest(ConsentRequest):
    scheme_id: Identifier


def _household(req, today):
    family = get_family_record(req.family_id)
    if not family:
        raise HTTPException(404, "Unknown sandbox Family ID.")
    audit = proactive_family_audit(req.family_id, as_of_date=today)
    member = next((m for m in audit["members"] if m["member_id"] == req.member_id), None)
    if member is None:
        raise HTTPException(404, "Member does not belong to this household.")
    return family, audit, member


def _family_layer(family, audit):
    roster = []
    for member, checked in zip(family["members"], audit["members"]):
        entry = {k: member.get(k) for k in ("member_id", "name", "relationship", "gender", "occupation", "date_of_birth_iso")}
        marital = member.get("marital_status")
        if member.get("is_widow"):
            marital = "Widowed"
        elif member.get("is_unmarried"):
            marital = "Unmarried"
        elif member.get("relationship") in ("Wife", "Husband", "Spouse"):
            marital = "Married"
        roster.append(dict(entry, age=checked["age"], marital_status=marital or "Unknown",
                           masked_id_status="[Aadhaar Redacted]"))
    history = FIXTURES["passbook_history"].get(audit["family_id"])
    return {
        "family_id": audit["family_id"], "source": "UP Family ID (OTP-Verified Sandbox)",
        "verification_mode": "simulated_otp", "roster": roster,
        "address": {k: audit[k] for k in ("state", "district", "tehsil", "village_or_ward", "residence_area")},
        "family_passbook": {"history_available": history is not None, "benefit_history": history or []},
        "proof_limitation": "Family ID alone is not legal proof of income or caste.",
    }


def _records(member_id, scopes, today):
    available = FIXTURES["issuer_records"].get(member_id, {})
    result = {}
    for slot in scopes:
        if slot in available:
            fields = available[slot]
            current = slot != "income_cert" or income_certificate_current(fields.get("issue_date_iso"), today)
            result[slot] = {"issuer": ISSUERS[slot], "record_id": f"DEMO-{member_id}-{slot}",
                            "current": current, "fields": fields}
    return result


def _evaluate(scheme, family, records, today):
    required = [s["slot_id"] for s in scheme["document_slots"] if s["required"]]
    missing = [slot for slot in required if slot not in records or not records[slot]["current"]]
    row = {"scheme_id": scheme["scheme_id"], "scheme_name": scheme["scheme_name"], "missing_slots": missing}
    if missing:
        row["missing_details"] = [
            {"slot_id": slot["slot_id"], "label": slot["label_en"],
             "action": "renew_and_upload" if slot["slot_id"] in records else "provide_document"}
            for slot in scheme["document_slots"] if slot["slot_id"] in missing
        ]
        return "track_b_needs_upload", row, None

    fields = {key: records[key]["fields"] for key in required}
    audit = audit_citizen_application(
        id_doc=IdentityDocData(**fields["id_card"]),
        income_doc=IncomeCertData(**fields["income_cert"]) if "income_cert" in fields else None,
        user_category=fields.get("caste_cert", {}).get("caste_category", family.get("caste_category", "")),
        residence_area=family["residence_area"], target_scheme_id=scheme["scheme_id"],
        extracted_slots=fields, uploaded_slot_ids=required, as_of_date=today,
    )
    if audit.overall_status == "APPLICATION_READY":
        return "track_a_fast_track", row, audit
    # Contradictory issuer evidence requires corrected documents, never a ready session.
    failed = [c for c in audit.document_checks if not c.passed and c.severity == "CRITICAL"]
    if failed:
        row["missing_slots"] = [s for s in required if any(s in c.affected_slots for c in failed)]
        row["reason"] = " ".join(c.message_en for c in failed)
        return "track_b_needs_upload", row, audit
    target = next(s for s in audit.scheme_matches if s.scheme_id == scheme["scheme_id"])
    row["reason"] = " ".join(target.failed_rules)
    return "blocked_statutory", row, audit


def _granted_scopes(request, family_id, member_id):
    signed_scopes = grant_for(request, "digilocker", family_id, member_id)
    if signed_scopes:
        return signed_scopes
    if grant_for(request, "family_otp", family_id):
        raise HTTPException(403, "Authorize the selected member's documents again.")
    grant = _grants.get(request.cookies.get(COOKIE, ""))
    if not grant or grant[0] <= monotonic() or grant[1:3] != (family_id, member_id):
        raise HTTPException(403, "Authorize the selected member's documents again.")
    return grant[3]


def guided_upload_evidence(request, family_id, member_id, scheme_id, required, physical):
    if grant_for(request, "family_otp", family_id):
        scopes = grant_for(request, "digilocker", family_id, member_id) or ()
    else:
        scopes = _granted_scopes(request, family_id, member_id)
    today = date.today()
    family, _, member = _household(ConsentRequest(family_id=family_id, member_id=member_id), today)
    if not any(s["scheme_id"] == scheme_id for s in member["eligible_schemes"]):
        raise HTTPException(409, "This scheme is outside the selected member's eligible tracks.")
    records = {s: r for s, r in _records(member_id, scopes, today).items()
               if s in required and s not in physical and r["current"]}
    missing = set(required) - records.keys() - physical.keys()
    if missing or not physical or not physical.keys() <= set(required):
        raise HTTPException(400, {"missing_slots": sorted(missing), "message": "Check the selected upload slots."})
    return family, records


def make_copilot_router():
    router = APIRouter(prefix="/api/copilot")
    # These async routes do not yield while reading/updating the small per-worker grant store.
    grants = _grants

    @router.get("/pack-links/{audit_id}")
    def pack_links(audit_id: str, request: Request, response: Response):
        with audit_store.edit(audit_id) as session:
            audit = session["audit_result"]
            if audit.overall_status != "APPLICATION_READY":
                raise HTTPException(409, "Resolve the audit findings first.")
            base = str(request.base_url).rstrip("/")
            tracking = session.get("tracking_id") or f"UP-{date.today().year}-EDIST-{secrets.token_hex(6).upper()}"
            url = build_verify_url(tracking, session["scheme_name"], audit.readiness_score, audit.overall_status, base)
            session.update(tracking_id=tracking, verify_base_url=base)
        response.headers["Cache-Control"] = "no-store"
        return {"application": f"/api/pdf/application?audit_id={audit_id}",
                "receipt": f"/api/pdf/receipt?audit_id={audit_id}", "portal_pack": f"/api/export/portal-pack/{audit_id}",
                "verify": url, "qr": "data:image/png;base64," + base64.b64encode(_generate_qr_code_bytes(url)).decode("ascii")}

    def check_consent(req, request):
        token = request.cookies.get(COOKIE, "")
        if not req.consent_granted:
            grants.pop(token, None)
            raise HTTPException(400, "Explicit consent_granted: true is required.")
        return token

    def preview_data(req, scopes):
        today = date.today()
        family, audit, member = _household(req, today)
        records = _records(req.member_id, scopes, today)
        tracks = {"track_a_fast_track": [], "track_b_needs_upload": [],
                  "blocked_statutory": list(member["blocked_statutory"])}
        schemes = {s["scheme_id"]: s for s in load_schemes_config()}
        for item in member["eligible_schemes"]:
            track, row, _ = _evaluate(schemes[item["scheme_id"]], family, records, today)
            tracks[track].append(row)

        return {"mode": "sandbox", "member_id": req.member_id, "as_of_date": today,
                "family_id_layer": _family_layer(family, audit),
                "digilocker_layer": {"source": "DigiLocker / API Setu (Sandbox Mode)",
                                     "consented_docs": scopes, "records": records,
                                     "unavailable_docs": [s for s in scopes if s not in records]}, **tracks}

    @router.get("/consent-preview")
    async def resume_preview(family_id: str, member_id: str, request: Request, response: Response):
        scopes = _granted_scopes(request, family_id, member_id)
        response.headers["Cache-Control"] = "no-store"
        return preview_data(ConsentRequest(family_id=family_id, member_id=member_id), scopes)

    @router.post("/digilocker-preview")
    async def preview(req: PreviewRequest, request: Request, response: Response):
        if req.verified_session:
            if not grant_for(request, "family_otp", req.family_id):
                raise HTTPException(403, "Verify Family ID and OTP again.")
            scopes = grant_for(request, "digilocker", req.family_id, req.member_id) or ()
            response.headers["Cache-Control"] = "no-store"
            return preview_data(req, scopes)
        previous = check_consent(req, request)
        scopes = tuple(dict.fromkeys(DOC_ALIASES.get(s, s) for s in req.consented_docs))
        if any(s not in ISSUERS for s in scopes):
            raise HTTPException(400, "Supported consent scopes: " + ", ".join(ISSUERS))
        data = preview_data(req, scopes)
        now = monotonic()
        grants.pop(previous, None)
        while grants and (next(iter(grants.values()))[0] <= now or len(grants) >= 128):
            grants.popitem(last=False)
        token = secrets.token_urlsafe(32)
        grants[token] = (now + GRANT_TTL, req.family_id, req.member_id, scopes)
        response.set_cookie(COOKIE, token, max_age=GRANT_TTL, path="/api", httponly=True,
                            samesite="strict", secure=request.url.scheme == "https")
        response.headers["Cache-Control"] = "no-store"
        return data

    @router.post("/fast-track-pack")
    async def fast_track(req: PackRequest, request: Request, response: Response):
        check_consent(req, request)
        scopes = _granted_scopes(request, req.family_id, req.member_id)
        started = perf_counter()
        today = date.today()
        family, _, member = _household(req, today)
        if not any(s["scheme_id"] == req.scheme_id for s in member["eligible_schemes"]):
            reason = next((r["reason"] for r in member["blocked_statutory"] if r["scheme_id"] == req.scheme_id), None)
            raise HTTPException(409, reason or "Scheme is not eligible for this member.")
        scheme = next(s for s in load_schemes_config() if s["scheme_id"] == req.scheme_id)
        records = _records(req.member_id, scopes, today)
        rules_start = perf_counter()
        track, row, audit = _evaluate(scheme, family, records, today)
        rules_ms = (perf_counter() - rules_start) * 1000
        if track != "track_a_fast_track":
            raise HTTPException(409, row)
        used = {s["slot_id"]: records[s["slot_id"]] for s in scheme["document_slots"] if s["required"]}
        fields = {s: r["fields"] for s, r in used.items()}
        tracking = f"UP-{today.year}-EDIST-{secrets.token_hex(6).upper()}"
        base = str(request.base_url).rstrip("/")
        verify_url = build_verify_url(tracking, scheme["scheme_name"], audit.readiness_score, audit.overall_status, base)
        payload = {
            "family_id": req.family_id, "member_id": req.member_id, "tracking_id": tracking,
            "scheme_id": req.scheme_id, "target_scheme_id": req.scheme_id, "verify_base_url": base,
            "scheme_name": scheme["scheme_name"], "department": scheme["department"],
            "applicant_data": {**fields["id_card"], "residence_area": family["residence_area"],
                               "tehsil": family.get("tehsil"), "village_or_ward": family.get("village_or_ward")},
            "audit_result": audit, "extracted_slots": fields, "digital_records": used,
        }
        response.headers["Cache-Control"] = "no-store"
        telemetry = {"total_ms": round((perf_counter() - started) * 1000, 2),
                     "rules_ms": round(rules_ms, 2), "issuer_record_count": len(used),
                     "ocr_calls": 0, "ocr_ms": 0, "llm_calls": 0, "retention_seconds": audit_store.TTL_SECONDS}
        economics = {"modeled_estimate": True, "prompt_tokens": 0, "completion_tokens": 0,
                     "total_tokens": 0, "estimated_api_cost_inr": 0}
        payload.update(pipeline_telemetry=telemetry, unit_economics=economics)
        audit_id = await asyncio.to_thread(audit_store.save, payload)
        result = {"mode": "sandbox", "audit_id": audit_id, "overall_status": audit.overall_status,
                "readiness_score": audit.readiness_score, "consistency_matrix": audit.consistency_matrix,
                "pipeline_telemetry": telemetry, "unit_economics": economics,
                "links": {"application": f"/api/pdf/application?audit_id={audit_id}",
                          "portal_pack": f"/api/export/portal-pack/{audit_id}",
                          "receipt": f"/api/pdf/receipt?audit_id={audit_id}", "verify": verify_url}}
        return result

    return router
