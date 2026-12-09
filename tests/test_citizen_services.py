import io
import secrets
from time import time

import jwt
from fastapi.testclient import TestClient
from PIL import Image
import pytest

import server
from src import audit_store, citizen_services as services
from src.rule_engine import AuditResult, load_schemes_config
from src.sandbox_auth import signature


FAMILY = "UP-FID-2026-881942"
MEMBER = "UP-M-881942-2"


def verify(client, family=FAMILY):
    start = client.post("/api/auth/sandbox-init", json={"purpose":"family_otp", "family_id":family}).json()
    state = start["state"]
    scopes = ["family_roster"]
    approved = client.post("/api/auth/sandbox-init", json={"state":state, "challenge_nonce":start["challenge_nonce"],
                           "otp":start["sandbox_otp_hint"], "consented_docs":scopes}).json()
    result = client.post("/api/auth/sandbox-exchange", json={**approved, "state":state, "family_id":family, "consented_docs":scopes})
    result.raise_for_status()
    return result.json()["consent_token"]


def test_vault_is_opt_in_private_and_expires():
    client = TestClient(server.app, base_url="https://testserver")
    path = f"/api/documents/{FAMILY}/{MEMBER}"
    headers = {"X-Document-Key":secrets.token_urlsafe(32)}
    assert client.get(path, headers=headers).status_code == 403
    token = verify(client)
    claims = jwt.decode(token, signature("jwt-key", "access-v1"), algorithms=["HS256"], audience="esathi-citizen", issuer="esathi-sandbox")
    assert claims["sub"] == FAMILY and claims["exp"] - claims["iat"] == 600
    assert client.get(path).status_code == 400
    assert client.get(path, headers=headers).json() == []
    photo = io.BytesIO()
    Image.new("RGB", (120, 80), "white").save(photo, "JPEG")
    item = path + "/income_cert"
    saved = client.put(item, headers=headers, content=photo.getvalue())
    assert saved.status_code == 200 and saved.json()["expires"] > time() + 6 * 86400
    assert client.get(item, headers=headers).content.startswith(b"\xff\xd8")
    with services._db() as (sql, _):
        assert bytes(sql("SELECT payload FROM esathi_saved_documents").fetchone()[0]).startswith(b"gAAAA")
    assert client.get(item, headers={"X-Document-Key":secrets.token_urlsafe(32)}).status_code == 404
    assert client.get(path.replace(MEMBER,"UP-M-410285-1"), headers=headers).status_code == 403
    assert client.put(item, headers=headers, content=b"unreadable").status_code == 422
    assert client.put(item, headers=headers, content=b"0"*(services.MAX_BYTES+1)).status_code == 413
    client.post("/api/auth/sandbox-signout")
    assert client.get(item, headers=headers).status_code == 403
    verify(client)
    assert client.get(item, headers=headers).status_code == 200
    assert client.delete(item, headers=headers).status_code == 204
    assert client.get(item, headers=headers).status_code == 404
    client.put(item, headers=headers, content=photo.getvalue()).raise_for_status()
    with services._db(True) as (sql, _):
        sql("UPDATE esathi_saved_documents SET expires=0")
    assert client.get(item, headers=headers).status_code == 404
    services.purge_expired_documents()
    with services._db() as (sql, _):
        assert sql("SELECT count(*) FROM esathi_saved_documents").fetchone()[0] == 0


@pytest.mark.parametrize("change", [{"aud":"unrelated-service"}, {"iss":"unrelated-issuer"}, {"exp":1}])
def test_private_routes_require_current_session_for_this_service(change):
    client = TestClient(server.app, base_url="https://testserver")
    token = verify(client)
    key = signature("jwt-key", "access-v1")
    claims = jwt.decode(token, key, algorithms=["HS256"], audience="esathi-citizen")
    claims.update(change)
    client.cookies.clear()
    client.cookies.set("esathi_family_otp", jwt.encode(claims, key, algorithm="HS256"))
    assert client.get(f"/api/documents/{FAMILY}/{MEMBER}",headers={"X-Document-Key":secrets.token_urlsafe(32)}).status_code == 403


@pytest.mark.parametrize("scheme", load_schemes_config(), ids=lambda s:s["scheme_id"])
def test_filing_uses_scheme_fields_and_idempotent_reference(scheme):
    client = TestClient(server.app)
    audit = AuditResult(overall_status="APPLICATION_READY", readiness_score=100, document_checks=[], scheme_matches=[],
                        summary_message_en="Ready", extracted_summary={"id_name":"Ramesh Kumar"})
    session = {"audit_result":audit,"applicant_data":{"full_name":"Ramesh Kumar"},"family_id":FAMILY,
               "member_id":MEMBER,"scheme_id":scheme["scheme_id"]}
    path = "/api/filing/" + audit_store.save(session)
    assert client.get(path).status_code == 403
    verify(client)
    data = client.get(path).json()
    assert data["scheme_id"] == scheme["scheme_id"] and data["name"] == "Ramesh Kumar"
    assert data["portal"] == scheme["direct_apply_url"] and len(data["sections"]) == len(scheme["form_sections"])
    assert client.post(path, json={"confirmed":False}).status_code == 400
    assert client.post(path, json={"confirmed":True,"fields":{"full_name":"Different name"}}).status_code == 422
    result = client.post(path, json={"confirmed":True}).json()
    assert result["reference"].startswith("DEMO-") and result == client.post(path,json={"confirmed":True}).json()
    assert client.get(path).json()["reference"] == result["reference"]
    assert client.get("/filing/"+scheme["scheme_id"]).status_code == 200
    assert client.get(path).headers["Cache-Control"] == "private, no-store"
