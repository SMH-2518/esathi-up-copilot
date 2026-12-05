"""Attach declarative AcroForm widget fields onto 1-page flagship PDF templates using PyMuPDF.

Reads field coordinate maps from `templates/form_field_maps/<scheme_id>.json`, verifies
100% zero-overlap against printed page text and page margins, stamps clean labels if absent,
attaches bordered fillable `fitz.Widget` fields onto `templates/forms/<scheme_id>.pdf`,
and updates `templates/forms/manifest.json` to `VERIFIED_ACROFORM` / `render_mode: "acroform"`.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Dict, List

import fitz

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

FIELD_MAPS_DIR = ROOT / "templates" / "form_field_maps"
TEMPLATES_DIR = ROOT / "templates" / "forms"
MANIFEST_PATH = TEMPLATES_DIR / "manifest.json"


def _validate_non_overlap(page: fitz.Page, widget_rects: List[fitz.Rect], margin: float = 20.0) -> None:
    """Ensure every widget rect sits strictly inside margins with zero overlap on text or other widgets."""
    bounds = page.rect
    safe_box = fitz.Rect(bounds.x0 + margin, bounds.y0 + margin, bounds.x1 - margin, bounds.y1 - margin)

    word_rects = [fitz.Rect(w[0], w[1], w[2], w[3]) for w in page.get_text("words")]

    for idx, r in enumerate(widget_rects):
        if not safe_box.contains(r):
            raise ValueError(f"Widget rect {r} violates {margin}pt page margins {safe_box}.")
        for wr in word_rects:
            if r.intersects(wr):
                raise ValueError(f"Widget rect {r} overlaps printed word bbox {wr}.")
        for jdx in range(idx + 1, len(widget_rects)):
            if r.intersects(widget_rects[jdx]):
                raise ValueError(f"Widget rect {r} overlaps sibling widget rect {widget_rects[jdx]}.")


def attach_fields_for_scheme(scheme_id: str) -> Dict[str, Any]:
    """Attach validated non-overlapping AcroForm widgets defined in form_field_maps/<scheme_id>.json."""
    map_path = FIELD_MAPS_DIR / f"{scheme_id}.json"
    pdf_path = TEMPLATES_DIR / f"{scheme_id}.pdf"
    if not map_path.exists():
        raise FileNotFoundError(f"Field map not found: {map_path}")
    if not pdf_path.exists():
        raise FileNotFoundError(f"Template PDF not found: {pdf_path}")

    cfg = json.loads(map_path.read_text(encoding="utf-8"))
    fields: List[Dict[str, Any]] = cfg.get("fields", [])

    doc = fitz.open(str(pdf_path))
    if len(doc) == 0:
        doc.close()
        raise ValueError(f"Empty PDF template: {pdf_path}")

    page0 = doc[0]
    header_text = cfg.get("title", "OFFICIAL PRE-FILLED CITIZEN APPLICATION FIELDS")
    header_y = float(cfg.get("header_y", 466))
    existing_text = page0.get_text()

    # Clear pre-existing widgets so re-running this script is 100% idempotent
    for pg in doc:
        for old_w in list(pg.widgets() or []):
            pg.delete_widget(old_w)

    # Draw clean section banner & field labels only if not already stamped onto the PDF canvas
    if header_text not in existing_text:
        page0.draw_rect(
            fitz.Rect(36, header_y, page0.rect.width - 36, header_y + 18),
            color=(0.12, 0.23, 0.54),
            fill=(0.93, 0.96, 1.0),
            width=0.8,
        )
        page0.insert_text(
            fitz.Point(42, header_y + 12.5),
            header_text,
            fontname="helv",
            fontsize=8.5,
            color=(0.12, 0.23, 0.54),
        )
        for f in fields:
            lr = f.get("label_rect")
            lbl = f.get("label") or f["name"]
            if lr:
                page0.insert_text(
                    fitz.Point(float(lr[0]), float(lr[1]) + 14.0),
                    f"{lbl}:",
                    fontname="helv",
                    fontsize=8.2,
                    color=(0.20, 0.25, 0.33),
                )

    # Validate 100% zero-overlap across all candidate widget boxes per page before adding
    rects_by_page: Dict[int, List[fitz.Rect]] = {}
    for f in fields:
        pg_idx = int(f.get("page", 0))
        if pg_idx >= len(doc):
            continue
        rects_by_page.setdefault(pg_idx, []).append(fitz.Rect(f["rect"]))
    for pg_idx, rlist in rects_by_page.items():
        _validate_non_overlap(doc[pg_idx], rlist, margin=20.0)

    attached_names: List[str] = []
    for f in fields:
        page_idx = int(f.get("page", 0))
        if page_idx >= len(doc):
            continue
        page = doc[page_idx]
        w = fitz.Widget()
        w.field_name = str(f["name"])
        w.field_type = fitz.PDF_WIDGET_TYPE_TEXT
        w.rect = fitz.Rect(f["rect"])
        w.text_font = "Helv"
        w.text_fontsize = float(f.get("font_size", 9))
        w.text_color = (0.06, 0.09, 0.16)
        w.border_width = 0.8
        w.border_color = (0.35, 0.45, 0.65)
        w.fill_color = (0.98, 0.99, 1.0)
        w.field_value = str(f.get("default", ""))
        page.add_widget(w)
        attached_names.append(w.field_name)

    out_bytes = doc.tobytes(garbage=3, deflate=True)
    doc.close()
    pdf_path.write_bytes(out_bytes)

    if MANIFEST_PATH.exists():
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        entry = manifest.get("schemes", {}).get(scheme_id)
        if entry:
            entry["widget_count"] = len(attached_names)
            entry["widget_names"] = attached_names
            entry["status"] = "VERIFIED_ACROFORM" if attached_names else entry["status"]
            entry["render_mode"] = "acroform" if attached_names else entry["render_mode"]
            MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    return {"scheme_id": scheme_id, "attached_widgets": attached_names, "zero_overlap_verified": True}


def main() -> int:
    parser = argparse.ArgumentParser(description="Attach validated non-overlapping AcroForm fields.")
    parser.add_argument("--scheme", help="Specific scheme_id to process (default: all maps).")
    args = parser.parse_args()

    FIELD_MAPS_DIR.mkdir(parents=True, exist_ok=True)
    maps = [FIELD_MAPS_DIR / f"{args.scheme}.json"] if args.scheme else sorted(FIELD_MAPS_DIR.glob("*.json"))
    if not maps:
        print(f"No field maps found in {FIELD_MAPS_DIR}. Nothing to attach.")
        return 0

    for mp in maps:
        res = attach_fields_for_scheme(mp.stem)
        print(f"Attached {len(res['attached_widgets'])} widgets to {res['scheme_id']} (zero_overlap=True)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
