"""Verification Suite for 20-Household UP Family ID Sandbox Registry & Boundary Traps."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

import server
from src.family_id import REGISTRY_LABEL

ROOT = Path(__file__).resolve().parent.parent


def _by_member(audit_data: dict, name: str) -> dict:
    return next(m for m in audit_data["members"] if m["name"] == name)


def test_registry_has_zero_hardcoded_schemes_and_matches_all_11_schemes():
    raw_text = (ROOT / "data" / "family_registry.json").read_text(encoding="utf-8")
    assert "eligible_schemes" not in raw_text
    assert "rejected_explanations" not in raw_text

    reg = json.loads(raw_text)
    assert reg["registry_label"] == REGISTRY_LABEL
    households = reg["households"]
    assert len(households) == 20

    client = TestClient(server.app)
    samples_resp = client.get("/api/family/samples")
    assert samples_resp.status_code == 200
    s_json = samples_resp.json()
    assert s_json["total"] == 20
    assert s_json["registry_label"] == REGISTRY_LABEL
    assert [g["group_number"] for g in s_json["groups"]] == [1, 2, 3, 4]

    matched_scheme_ids = set()
    for hh in households:
        fid = hh["family_id"]
        resp = client.get(f"/api/family/{fid}")
        assert resp.status_code == 200, fid
        payload = resp.json()
        assert payload["success"] is True
        assert payload["registry_label"] == REGISTRY_LABEL
        ration = client.get(f"/api/family/{hh['ration_card_no']}")
        assert ration.status_code == 200
        assert ration.json()["data"]["family_id"] == fid
        for m in payload["data"]["members"]:
            for es in m["eligible_schemes"]:
                matched_scheme_ids.add(es["scheme_id"])

    expected_11 = {
        "up_post_matric_obc",
        "up_post_matric_sc_st",
        "up_kanya_sumangala",
        "up_old_age_pension",
        "up_widow_pension",
        "up_divyang_pension",
        "up_samuhik_vivah",
        "up_pm_kisan_agristack",
        "up_krishak_durghatna",
        "up_cm_yuva",
        "up_vishwakarma_2",
    }
    assert matched_scheme_ids == expected_11


def test_group4_boundary_and_rejection_traps():
    client = TestClient(server.app)

    # 17: UP-FID-2026-105492 (Aligarh Rural Rs 50k > 46,080 cap)
    d17 = client.get("/api/family/UP-FID-2026-105492").json()["data"]
    jagdish = _by_member(d17, "Jagdish Sharma")
    sharda = _by_member(d17, "Sharda Sharma")
    pradeep = _by_member(d17, "Pradeep Sharma")
    assert jagdish["eligible_schemes"] == []
    assert any("46,080" in r for r in jagdish["rejected_explanations"])
    assert sharda["eligible_schemes"] == []
    assert any("46,080" in r for r in sharda["rejected_explanations"])
    assert [s["scheme_id"] for s in pradeep["eligible_schemes"]] == ["up_vishwakarma_2"]

    # 18: UP-FID-2026-206814 (Ghaziabad Urban Rs 4.80L -> all 4 members get 0 schemes)
    d18 = client.get("/api/family/UP-FID-2026-206814").json()["data"]
    assert d18["total_proactive_schemes_found"] == 0
    for mem in d18["members"]:
        assert mem["eligible_schemes"] == []
    ashok = _by_member(d18, "Ashok Kumar Tyagi")
    nikhil = _by_member(d18, "Nikhil Tyagi")
    assert any("PM-KISAN blocked" in r for r in ashok["rejected_explanations"])
    assert any("CM-YUVA blocked" in r for r in nikhil["rejected_explanations"])

    # 19: UP-FID-2026-307925 (Jaunpur Rural Rs 42k)
    d19 = client.get("/api/family/UP-FID-2026-307925").json()["data"]
    rameshwar = _by_member(d19, "Rameshwar Maurya")
    sandeep = _by_member(d19, "Sandeep Maurya")
    aarti = _by_member(d19, "Aarti Maurya")
    assert rameshwar["eligible_schemes"] == []
    assert any("14 months" in r for r in rameshwar["rejected_explanations"])
    assert sandeep["eligible_schemes"] == []
    assert any("35%" in r for r in sandeep["rejected_explanations"])
    aarti_ids = {s["scheme_id"] for s in aarti["eligible_schemes"]}
    assert aarti_ids == {"up_post_matric_obc", "up_kanya_sumangala"}
    assert "up_samuhik_vivah" not in aarti_ids
    assert any("Samuhik Vivah blocked" in r for r in aarti["rejected_explanations"])

    # 20: UP-FID-2026-408136 (Ballia Rural Rs 1.50L, 3 children)
    d20 = client.get("/api/family/UP-FID-2026-408136").json()["data"]
    kamleshwar = _by_member(d20, "Kamleshwar Chauhan")
    aman = _by_member(d20, "Aman Chauhan")
    tannu = _by_member(d20, "Tannu Chauhan")
    assert [s["scheme_id"] for s in kamleshwar["eligible_schemes"]] == ["up_pm_kisan_agristack"]
    assert any("80 days" in r for r in kamleshwar["rejected_explanations"])
    assert [s["scheme_id"] for s in aman["eligible_schemes"]] == ["up_post_matric_obc"]
    assert tannu["eligible_schemes"] == []
    assert any("2-child norm" in r for r in tannu["rejected_explanations"])
