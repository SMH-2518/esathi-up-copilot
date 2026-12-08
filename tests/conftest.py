"""Isolated source and output directories for form ingestion tests."""
import shutil
from pathlib import Path

import pymupdf
import pytest

from scripts import ingest_forms


@pytest.fixture(autouse=True)
def isolated_audit_storage(tmp_path, monkeypatch):
    # Application imports may load a developer's deployment URL from .env.
    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("AUDIT_SQLITE_PATH", str(tmp_path / "audits.sqlite3"))


@pytest.fixture
def ingested_manifest(tmp_path, monkeypatch):
    source_root = Path(ingest_forms.ROOT)
    raw = tmp_path / "raw_forms"
    forms = tmp_path / "templates/forms"
    maps = tmp_path / "templates/form_field_maps"
    rules = tmp_path / "rules/up_schemes.json"
    raw.mkdir()
    rules.parent.mkdir()
    shutil.copyfile(source_root / "rules/up_schemes.json", rules)
    shutil.copytree(source_root / "templates/form_field_maps", maps)

    def write_pdf(filename, title, description):
        with pymupdf.open() as doc:
            page = doc.new_page()
            page.insert_text((40, 60), title)
            page.insert_text((40, 85), description)
            doc.save(raw / filename)

    for field_map in sorted(maps.glob("*.json")):
        write_pdf(field_map.stem + ".pdf", "Uttar Pradesh synthetic test application",
                  "scheme_id: " + field_map.stem)
    write_pdf("Kcc.pdf", "Kisan Credit Card", "Synthetic bank loan application for agricultural credit")
    write_pdf("CM_Group_Wedding_Scheme.pdf", "Group wedding", "Duplicate synthetic test form without official header")

    for attr, path in {
        "ROOT": tmp_path, "RAW_FORMS_DIR": raw, "TEMPLATES_DIR": forms,
        "QUARANTINE_DIR": forms / "_quarantine", "MANIFEST_PATH": forms / "manifest.json",
        "SCHEMES_CONFIG_PATH": rules,
    }.items():
        monkeypatch.setattr(ingest_forms, attr, path)
    return ingest_forms.run_ingestion()
