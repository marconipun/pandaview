"""Check uploaded images and make web-friendly copies.

Every upload is re-encoded as JPEG: this rejects files that only pretend to be images,
applies the camera's rotation, and strips EXIF metadata such as GPS location.
"""

import io
from dataclasses import dataclass

import pillow_heif
from PIL import Image, ImageOps, UnidentifiedImageError

pillow_heif.register_heif_opener()  # iPhone HEIC/HEIF photos

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP", "HEIF", "MPO"}
FULL_SIZE = 2000  # longest side, px
THUMB_SIZE = 480
MAX_PIXELS = 50_000_000  # refuse decompression bombs

Image.MAX_IMAGE_PIXELS = MAX_PIXELS


class InvalidImage(ValueError):
    pass


@dataclass
class ProcessedImage:
    full: bytes
    thumb: bytes
    width: int
    height: int


def _jpeg(img: Image.Image, longest: int, quality: int) -> bytes:
    copy = img.copy()
    copy.thumbnail((longest, longest), Image.Resampling.LANCZOS)
    out = io.BytesIO()
    copy.save(out, format="JPEG", quality=quality, optimize=True, progressive=True)
    return out.getvalue()


def process_image(data: bytes) -> ProcessedImage:
    try:
        with Image.open(io.BytesIO(data)) as probe:
            fmt = probe.format
            probe.verify()
        if fmt not in ALLOWED_FORMATS:
            raise InvalidImage("Use a JPEG, PNG, WebP or HEIC photo")
        with Image.open(io.BytesIO(data)) as img:
            img = ImageOps.exif_transpose(img)
            if img.mode != "RGB":
                # Flatten transparency onto white.
                background = Image.new("RGB", img.size, "white")
                rgba = img.convert("RGBA")
                background.paste(rgba, mask=rgba.split()[-1])
                img = background
            full = _jpeg(img, FULL_SIZE, 85)
            thumb = _jpeg(img, THUMB_SIZE, 78)
            width, height = Image.open(io.BytesIO(full)).size
    except InvalidImage:
        raise
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError) as e:
        raise InvalidImage("This file isn't a photo we can read") from e
    return ProcessedImage(full=full, thumb=thumb, width=width, height=height)
