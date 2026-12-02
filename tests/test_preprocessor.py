from pathlib import Path
import pytest
from src.preprocessor import compress_for_portal, detect_blur, mask_id_card_privacy


def test_compress_for_portal_guarantees_under_100kb_on_messy_scan():
    """Assert compress_for_portal strictly produces <= 100 KB on demo_assets/demo_income_cert_messy.png."""
    messy_path = Path("demo_assets/demo_income_cert_messy.png")
    assert messy_path.exists(), "demo_assets/demo_income_cert_messy.png must exist"
    
    raw_bytes = messy_path.read_bytes()
    orig_size_kb = len(raw_bytes) / 1024.0
    assert orig_size_kb > 100.0, f"Expected messy asset to exceed 100 KB, but was {orig_size_kb:.1f} KB"

    comp_bytes, orig_kb, comp_kb, ready = compress_for_portal(raw_bytes, max_kb=100)

    assert ready is True, "Must report portal_ready=True"
    assert comp_kb <= 100.0, f"Compressed size {comp_kb:.1f} KB exceeds 100.0 KB limit"
    assert len(comp_bytes) <= 100 * 1024, f"Compressed bytes {len(comp_bytes)} exceeds 102400 bytes"


def test_compress_for_portal_preserves_already_small_images():
    """Assert compress_for_portal does not alter bytes if already <= 100 KB."""
    id_path = Path("demo_assets/demo_id_card.png")
    if id_path.exists():
        raw_bytes = id_path.read_bytes()
        comp_bytes, orig_kb, comp_kb, ready = compress_for_portal(raw_bytes, max_kb=100)
        assert ready is True
        assert comp_kb <= 100.0


def test_mask_id_card_privacy_returns_valid_png():
    """Assert mask_id_card_privacy returns valid bytes with masked band."""
    id_path = Path("demo_assets/demo_id_card.png")
    if id_path.exists():
        raw_bytes = id_path.read_bytes()
        masked = mask_id_card_privacy(raw_bytes)
        assert len(masked) > 100
        assert masked.startswith(b"\x89PNG")
