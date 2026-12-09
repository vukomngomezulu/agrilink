"""Product image storage on disk (replaces base64-in-the-database).

A farmer still uploads a base64 data URL; we decode it once, write the full
image and a downscaled thumbnail to AGRILINK_MEDIA_DIR, and store only the file
paths on the row. GET /products/{id}/image streams the file. Keeps the DB small
and the product-list JSON light.
"""
import base64
import os
import uuid
from io import BytesIO
from pathlib import Path

from PIL import Image

MEDIA_DIR = Path(os.getenv("AGRILINK_MEDIA_DIR", Path(__file__).parent / "media" / "products"))
MEDIA_DIR.mkdir(parents=True, exist_ok=True)

_EXT = {"image/png": ".png", "image/jpeg": ".jpg", "image/jpg": ".jpg",
        "image/gif": ".gif", "image/webp": ".webp"}
THUMB_MAX = (400, 400)


def save_data_url(data_url: str):
    """Decode a validated image data URL to (image_path, thumb_path, mime).
    Returns (None, None, None) if it can't be decoded."""
    try:
        header, b64 = data_url.split(";base64,", 1)
        mime = header[5:].lower()
        raw = base64.b64decode(b64)
    except Exception:
        return None, None, None
    if mime not in _EXT:
        return None, None, None
    try:                                   # must be a real, decodable image
        Image.open(BytesIO(raw)).verify()
    except Exception:
        return None, None, None
    ext = _EXT[mime]
    stem = uuid.uuid4().hex
    img_path = MEDIA_DIR / f"{stem}{ext}"
    img_path.write_bytes(raw)
    thumb_path = MEDIA_DIR / f"{stem}_thumb.jpg"
    try:
        im = Image.open(BytesIO(raw)).convert("RGB")
        im.thumbnail(THUMB_MAX)
        im.save(thumb_path, "JPEG", quality=80)
        thumb = str(thumb_path)
    except Exception:
        thumb = str(img_path)   # fall back to the full image if thumbnailing fails
    return str(img_path), thumb, mime


def read_bytes(path: str):
    try:
        return Path(path).read_bytes()
    except Exception:
        return None


def delete(*paths):
    for p in paths:
        if not p:
            continue
        try:
            Path(p).unlink()
        except Exception:
            pass
