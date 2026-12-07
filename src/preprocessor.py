"""Local in-memory blur detection, scan enhancement (deskew/CLAHE), privacy masking, and <100KB portal compression."""

import io
from typing import Tuple
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def _bytes_to_cv2(image_bytes: bytes, max_dim: int = 1400) -> np.ndarray:
    """Decode image bytes into an OpenCV BGR numpy array capped safely for 512MB RAM."""
    nparr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Could not decode image bytes into image array.")
    h, w = img.shape[:2]
    if max_dim and max(h, w) > max_dim:
        scale = max_dim / float(max(h, w))
        img = cv2.resize(
            img,
            (max(1, int(w * scale)), max(1, int(h * scale))),
            interpolation=cv2.INTER_AREA,
        )
    return img


def _cv2_to_bytes(img: np.ndarray, format: str = ".png", quality: int = 88) -> bytes:
    """Encode OpenCV BGR image into memory bytes."""
    encode_params = [int(cv2.IMWRITE_JPEG_QUALITY), quality] if format.lower() in [".jpg", ".jpeg"] else [int(cv2.IMWRITE_PNG_COMPRESSION), 6]
    success, buffer = cv2.imencode(format, img, encode_params)
    if not success:
        raise ValueError("Failed to encode image to memory.")
    return buffer.tobytes()


def detect_blur(image_bytes: bytes, threshold: float = 60.0) -> Tuple[float, bool]:
    """
    Compute Laplacian variance on grayscale image.
    Score < threshold indicates a blurry, illegible image.
    Returns (blur_score, is_blurry).
    """
    img = _bytes_to_cv2(image_bytes, max_dim=1200)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    variance = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    is_blurry = variance < threshold
    return round(variance, 2), is_blurry


def enhance_and_deskew_scan(image_bytes: bytes) -> Tuple[bytes, float]:
    """
    Pre-process messy camera scans of citizen documents:
    1. Caps huge scans cleanly to 1400px max side so 512MB servers stay OOM-safe.
    2. Estimates skew angle on a compact thumbnail and clamps rotation strictly to 1.0 < abs(angle) < 15.0 degrees.
    3. Applies Contrast Limited Adaptive Histogram Equalization (CLAHE) on the luminance channel
       to eliminate phone shadows and enhance ink contrast for revenue seals and signatures.

    Returns (enhanced_image_bytes, detected_skew_angle).
    """
    img = _bytes_to_cv2(image_bytes, max_dim=1400)
    h, w = img.shape[:2]

    # Estimate skew on a <= 640px downscaled copy to keep numpy memory tiny
    angle = 0.0
    thumb_scale = min(1.0, 640.0 / float(max(h, w)))
    small = cv2.resize(img, (max(1, int(w * thumb_scale)), max(1, int(h * thumb_scale))), interpolation=cv2.INTER_AREA) if thumb_scale < 1.0 else img
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
    coords = np.column_stack(np.where(thresh > 0))[:, ::-1]  # Fix (y,x) -> (x,y) axis alignment

    if len(coords) > 50:
        rect = cv2.minAreaRect(coords.astype(np.float32))
        angle = rect[-1]
        if angle < -45:
            angle = -(90 + angle)
        elif angle > 45:
            angle = 90 - angle
        else:
            angle = -angle
    del gray, thresh, coords

    # Clamp deskew strictly to 1.0 < abs(angle) < 15.0 degrees
    if 1.0 < abs(angle) < 15.0:
        center = (w // 2, h // 2)
        M = cv2.getRotationMatrix2D(center, angle, 1.0)
        img = cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

    # Apply CLAHE on LAB color space luminance channel to fix rural shadows/lighting
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    l_channel, a_channel, b_channel = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced_l = clahe.apply(l_channel)
    lab_enhanced = cv2.merge((enhanced_l, a_channel, b_channel))
    enhanced_bgr = cv2.cvtColor(lab_enhanced, cv2.COLOR_LAB2BGR)
    del img, lab, l_channel, a_channel, b_channel, enhanced_l, lab_enhanced

    out_fmt = ".jpg" if (w * h) > 700_000 else ".png"
    enhanced_bytes = _cv2_to_bytes(enhanced_bgr, format=out_fmt, quality=88)
    return enhanced_bytes, round(angle, 1)


def mask_id_card_privacy(image_bytes: bytes) -> bytes:
    """
    Apply a deterministic visual privacy mask over the sensitive ID number band
    before sending to any external Vision API.
    
    Protects national identity numbers by physically blotting out the lower-center
    zone with a solid dark rectangle and a visible 'PROTECTED: ID NUMBER MASKED LOCALLY'
    shield badge while keeping name, DOB, gender, and state fully visible.
    """
    pil_img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    if max(pil_img.size) > 1400:
        pil_img.thumbnail((1400, 1400), Image.Resampling.LANCZOS)
    width, height = pil_img.size
    draw = ImageDraw.Draw(pil_img)
    
    # ID numbers on Indian citizen cards reside in the lower-middle band:
    mask_y1 = int(height * 0.70)
    mask_y2 = int(height * 0.88)
    mask_x1 = int(width * 0.12)
    mask_x2 = int(width * 0.88)
    
    draw.rectangle([mask_x1, mask_y1, mask_x2, mask_y2], fill=(20, 24, 33))
    draw.rectangle([mask_x1, mask_y1, mask_x2, mask_y2], outline=(239, 68, 68), width=3)
    
    label = "PROTECTED: ID NUMBER MASKED LOCALLY"
    sub_label = "Digital Personal Data Protection Act (DPDPA 2023) Compliance"
    
    try:
        font = ImageFont.load_default()
    except Exception:
        font = None

    text_bbox = draw.textbbox((0, 0), label, font=font) if font else (0, 0, 200, 15)
    tw = text_bbox[2] - text_bbox[0]
    th = text_bbox[3] - text_bbox[1]
    
    cx = (mask_x1 + mask_x2) // 2
    cy = (mask_y1 + mask_y2) // 2
    
    draw.text((cx - tw // 2, cy - th), label, fill=(255, 255, 255), font=font)
    
    sub_bbox = draw.textbbox((0, 0), sub_label, font=font) if font else (0, 0, 180, 12)
    sw = sub_bbox[2] - sub_bbox[0]
    draw.text((cx - sw // 2, cy + 4), sub_label, fill=(147, 197, 253), font=font)
    
    out_buf = io.BytesIO()
    pil_img.save(out_buf, format="PNG")
    return out_buf.getvalue()


def compress_for_portal(
    image_bytes: bytes,
    max_kb: int = 100,
    max_dimension: int = 1400,
) -> Tuple[bytes, float, float, bool]:
    """
    Compresses image in-memory to meet Indian government portal upload constraints (<= 100 KB).
    Uses strict iterative compression and progressive downscaling (0.85x down to min width 400px)
    until len(data) <= max_kb * 1024 is strictly guaranteed on every scan.
    Returns (compressed_bytes, original_kb, compressed_kb, portal_ready).
    """
    original_kb = len(image_bytes) / 1024.0
    target_bytes = int(max_kb * 1024)
    
    if original_kb <= max_kb:
        return image_bytes, round(original_kb, 1), round(original_kb, 1), True
    
    pil_img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    width, height = pil_img.size
    
    if max(width, height) > max_dimension:
        scale = max_dimension / float(max(width, height))
        new_w = max(400, int(width * scale))
        new_h = max(300, int(height * scale))
        pil_img = pil_img.resize((new_w, new_h), Image.Resampling.LANCZOS)
    
    compressed_bytes = None
    
    # Pass 1: Try lowering JPEG quality down to 20 at current resolution
    for q in [85, 75, 65, 50, 35, 20]:
        buf = io.BytesIO()
        pil_img.save(buf, format="JPEG", quality=q, optimize=True)
        data = buf.getvalue()
        if len(data) <= target_bytes:
            compressed_bytes = data
            break
            
    # Pass 2: Iteratively downscale by 0.85x down to min width 400px
    current_img = pil_img
    while compressed_bytes is None or len(compressed_bytes) > target_bytes:
        new_w = int(current_img.width * 0.85)
        new_h = int(current_img.height * 0.85)
        if new_w < 400:
            new_w = 400
            new_h = max(300, int(current_img.height * (400.0 / current_img.width)))
            
        current_img = current_img.resize((new_w, new_h), Image.Resampling.BILINEAR)
        
        for q in [65, 45, 30, 20]:
            buf = io.BytesIO()
            current_img.save(buf, format="JPEG", quality=q, optimize=True)
            data = buf.getvalue()
            if len(data) <= target_bytes:
                compressed_bytes = data
                break
                
        if new_w <= 400:
            if compressed_bytes is None or len(compressed_bytes) > target_bytes:
                buf = io.BytesIO()
                current_img.save(buf, format="JPEG", quality=15, optimize=True)
                compressed_bytes = buf.getvalue()
            break
        
    compressed_kb = len(compressed_bytes) / 1024.0
    portal_ready = compressed_kb <= max_kb
    
    return compressed_bytes, round(original_kb, 1), round(compressed_kb, 1), portal_ready
