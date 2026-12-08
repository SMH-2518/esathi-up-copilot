#!/usr/bin/env python3
"""Automated 4-Family Quality, Anti-Smear, Privacy & Visual Contact-Sheet Verification Gate.

Audits every generated file across our 4 Showcase Families:
  1. UP-FID-2026-881942 (Ram Prasad — Lucknow OBC)
  2. UP-FID-2026-410285 (Harihar Ram — Varanasi SC)
  3. UP-FID-2026-614720 (Mahendra Singh Yadav — Jhansi Farmer PM-KISAN)
  4. UP-FID-2026-307925 (Rameshwar Maurya — Jaunpur Boundary Traps)

Exits non-zero on ANY blur/smear defect on clean scans, missed failure on intentional
negative scans (*_BLURRY.jpg / *_SMEARED.jpg), or any 12-digit / template-leak string.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import sys
from typing import Any, Dict, List, Tuple

from PIL import Image, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.local_ocr import extract_raw_text_local  # noqa: E402
from src.preprocessor import analyze_regional_blur  # noqa: E402

SHOWCASE_FAMILIES = [
    ("UP-FID-2026-881942", "01_UP-FID-2026-881942_Ram_Prasad"),
    ("UP-FID-2026-410285", "02_UP-FID-2026-410285_Harihar_Ram"),
    ("UP-FID-2026-614720", "05_UP-FID-2026-614720_Mahendra_Singh_Yadav"),
    ("UP-FID-2026-307925", "19_UP-FID-2026-307925_Rameshwar_Maurya"),
]

TWELVE_DIGIT_RE = re.compile(r"(?<!\d)\d{4}[\s\-]?\d{4}[\s\-]?\d{4}(?!\d)")


def _build_contact_sheet(entries: List[Tuple[Path, str, float, bool]], out_path: Path) -> None:
    """Stitch clean showcase thumbnails into a single scannable visual contact sheet."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cols = 4
    cell_w, cell_h = 340, 275
    rows = max(1, (len(entries) + cols - 1) // cols)
    sheet = Image.new("RGB", (cols * cell_w, rows * cell_h + 64), (248, 250, 252))
    draw = ImageDraw.Draw(sheet)
    draw.rectangle([0, 0, sheet.width, 54], fill=(29, 10, 105))
    draw.text(
        (20, 18),
        f"e-Sathi UP Co-Pilot v2 • 4-Family Anti-Smear & Privacy Contact Sheet ({len(entries)} Clean Docs)",
        fill=(255, 255, 255),
    )

    for idx, (img_path, label, score, passed) in enumerate(entries):
        r = idx // cols
        c = idx % cols
        x0 = c * cell_w + 10
        y0 = 64 + r * cell_h + 6
        box_w, box_h = cell_w - 20, cell_h - 14
        border_col = (21, 128, 61) if passed else (185, 28, 28)
        draw.rectangle([x0, y0, x0 + box_w, y0 + box_h], fill=(255, 255, 255), outline=border_col, width=2)

        try:
            with Image.open(img_path) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
                im.thumbnail((box_w - 12, box_h - 54), Image.Resampling.LANCZOS)
                px = x0 + (box_w - im.width) // 2
                py = y0 + 8
                sheet.paste(im, (px, py))
        except Exception:
            pass

        status_txt = "PASS" if passed else "FAIL"
        draw.text((x0 + 8, y0 + box_h - 40), label[:46], fill=(15, 23, 42))
        draw.text((x0 + 8, y0 + box_h - 22), f"blur={score:.1f} | {status_txt}", fill=border_col)

    sheet.save(out_path, format="PNG", optimize=True)


def run_quality_gate() -> Dict[str, Any]:
    demo_root = ROOT / "demo_kits"
    errors: List[str] = []
    clean_passed = 0
    negative_caught = 0
    leaks_12digit: List[str] = []
    leaks_late_husband: List[str] = []
    leaks_ram_prasad: List[str] = []
    leaks_azamgarh: List[str] = []
    contact_entries: List[Tuple[Path, str, float, bool]] = []

    reg_raw = (ROOT / "data" / "family_registry.json").read_text(encoding="utf-8")
    if "Late Husband of" in reg_raw:
        leaks_late_husband.append("data/family_registry.json")
        errors.append("Found 'Late Husband of' in data/family_registry.json")

    for fid, folder_name in SHOWCASE_FAMILIES:
        fam_dir = demo_root / folder_name
        if not fam_dir.exists():
            errors.append(f"Missing showcase folder: {fam_dir}")
            continue

        sum_file = fam_dir / "family_summary.json"
        if sum_file.exists():
            sum_txt = sum_file.read_text(encoding="utf-8")
            if "Late Husband of" in sum_txt:
                leaks_late_husband.append(str(sum_file.relative_to(ROOT)))
                errors.append(f"Found 'Late Husband of' in {sum_file}")

        for img_path in sorted(list(fam_dir.rglob("*.jpg")) + list(fam_dir.rglob("*.png"))):
            rel_label = f"{fid}/{img_path.parent.name}/{img_path.name}"
            is_negative = any(tag in img_path.name.upper() for tag in ("BLURRY", "SMEARED"))
            raw_bytes = img_path.read_bytes()

            blur_info = analyze_regional_blur(raw_bytes, include_heatmap=False)
            g_score = float(blur_info["global_blur_score"])
            is_blurry = bool(blur_info["is_blurry"])
            failed_tiles = int(blur_info["failed_tiles_count"])

            if is_negative:
                if not is_blurry:
                    errors.append(f"Negative test scan NOT caught as blurry/smeared: {rel_label} (g={g_score}, failed={failed_tiles})")
                else:
                    negative_caught += 1
            else:
                if is_blurry or failed_tiles != 0:
                    errors.append(
                        f"Clean showcase doc failed blur/smudge gate: {rel_label} "
                        f"(is_blurry={is_blurry}, reason={blur_info['blur_reason']}, g={g_score}, failed_tiles={failed_tiles})"
                    )
                else:
                    clean_passed += 1
                    contact_entries.append((
                        img_path,
                        f"{img_path.parent.name[:16]}/{img_path.name}",
                        g_score,
                        True,
                    ))

            # Local OCR privacy & template-leak audit (only on non-blurry/non-smeared docs or all docs)
            if not is_negative:
                ocr_res = extract_raw_text_local(raw_bytes)
                raw_text = ocr_res.get("raw_text") or ""

                # 1. Check 12-digit numeric sequences (excluding 14+ digit e-District serials)
                if TWELVE_DIGIT_RE.search(raw_text):
                    hits = TWELVE_DIGIT_RE.findall(raw_text)
                    leaks_12digit.append(f"{rel_label}: {hits}")
                    errors.append(f"12-digit leak detected in {rel_label}: {hits}")

                # 2. Check "Late Husband of"
                if "late husband of" in raw_text.lower():
                    leaks_late_husband.append(rel_label)
                    errors.append(f"'Late Husband of' string detected in {rel_label}")

                # 3. Check "Ram Prasad" in fee receipts outside Family UP-FID-2026-881942
                if "fee_receipt" in img_path.name and fid != "UP-FID-2026-881942":
                    if "ram prasad" in raw_text.lower():
                        leaks_ram_prasad.append(rel_label)
                        errors.append(f"Template leak 'Ram Prasad' found in {rel_label}")

                # 4. Check leftover Azamgarh on non-Azamgarh Form-5 Birth Certificates
                if "birth_cert_form5" in img_path.name:
                    low_ocr = raw_text.lower()
                    if "आजमगढ़" in raw_text or "azamgarh" in low_ocr or "azamagat" in low_ocr:
                        leaks_azamgarh.append(rel_label)
                        errors.append(f"Leftover Azamgarh ink found in {rel_label}")

    contact_sheet_path = ROOT / "verification_previews" / "4_family_contact_sheet.png"
    _build_contact_sheet(contact_entries, contact_sheet_path)

    return {
        "families_checked": len(SHOWCASE_FAMILIES),
        "clean_docs_passed": clean_passed,
        "negative_docs_caught": negative_caught,
        "leaks_12digit_count": len(leaks_12digit),
        "leaks_late_husband_count": len(leaks_late_husband),
        "leaks_ram_prasad_count": len(leaks_ram_prasad),
        "leaks_azamgarh_count": len(leaks_azamgarh),
        "contact_sheet_path": str(contact_sheet_path.relative_to(ROOT).as_posix()),
        "contact_sheet_kb": round(contact_sheet_path.stat().st_size / 1024.0, 2),
        "errors": errors,
        "passed": len(errors) == 0,
    }


def main() -> int:
    summary = run_quality_gate()
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
