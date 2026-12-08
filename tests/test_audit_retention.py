from concurrent.futures import ThreadPoolExecutor
from fastapi import HTTPException
from fastapi.testclient import TestClient
import pytest

import server
from src import audit_store
from src.rule_engine import AuditResult


def record(number, status="APPLICATION_READY"):
    return {"audit_result": AuditResult(overall_status=status, readiness_score=100,
                                        document_checks=[], scheme_matches=[], summary_message_en="ready",
                                        extracted_summary={}),
            "scheme_name": "Demo scheme", "family_id": f"demo-{number}",
            "slot_files": {"id_card": f"private-attachment-{number}".encode()}}


def test_concurrent_uploads_reopen_independently_and_expire_together(monkeypatch):
    monkeypatch.setattr(audit_store, "now", lambda: 1000)
    with ThreadPoolExecutor(5) as pool:
        ids = list(pool.map(lambda n: audit_store.save(record(n)), range(5)))
    assert len(set(ids)) == 5
    for n, aid in enumerate(ids):
        review = audit_store.get(aid)
        assert review["family_id"] == f"demo-{n}" and "slot_files" not in review
        assert audit_store.get(aid, attachments=True)["slot_files"] == record(n)["slot_files"]
    rejected = audit_store.save(record(5, "REJECTION_RISK_DETECTED"))
    assert not audit_store.get(rejected, attachments=True)["slot_files"]

    with audit_store._database() as (execute, _):
        rows = execute("SELECT lookup,payload FROM esathi_audit_results").fetchall()
        assert len(rows) == 6 and all(key not in ids and b"demo-" not in bytes(data) for key, data in rows)
        files = execute("SELECT payload FROM esathi_audit_files").fetchall()
        assert len(files) == 5 and all(b"private-attachment" not in bytes(data) for data, in files)

    monkeypatch.setattr(audit_store, "now", lambda: 1599)
    with audit_store.edit(ids[0]) as saved:
        saved["tracking_id"] = "updated"
    monkeypatch.setattr(audit_store, "now", lambda: 1600)
    client = TestClient(server.app)
    assert client.post("/api/audit/resume", json={"audit_id": ids[0]}).status_code == 400
    assert client.get(f"/api/export/portal-pack/{ids[0]}").status_code == 400
    audit_store.purge_expired()
    with audit_store._database() as (execute, _):
        for table in ("esathi_audit_results", "esathi_audit_files"):
            assert execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0


def test_concurrent_pack_links_keep_a_single_tracking_id():
    aid = audit_store.save(record(1))
    with TestClient(server.app) as client, ThreadPoolExecutor(5) as pool:
        def get_verify_url(_):
            response = client.get(f"/api/copilot/pack-links/{aid}")
            response.raise_for_status()
            return response.json()["verify"]
        urls = set(pool.map(get_verify_url, range(5)))
    assert len(urls) == 1
    assert audit_store.get(aid)["tracking_id"] in urls.pop()


def test_attachment_failure_rolls_back_entire_result():
    with audit_store._database(write=True) as (execute, _):
        execute("""CREATE TRIGGER fail_attachment BEFORE INSERT ON esathi_audit_files
                   BEGIN SELECT RAISE(ABORT, 'simulated storage failure'); END""")
    with pytest.raises(HTTPException) as error:
        audit_store.save(record(1))
    assert error.value.status_code == 503
    with audit_store._database() as (execute, _):
        assert execute("SELECT count(*) FROM esathi_audit_results").fetchone()[0] == 0
