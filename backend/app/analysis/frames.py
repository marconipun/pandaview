"""Stills from walkthrough videos, with their timestamps; near-identical frames are dropped."""

import io
import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from app.videos import InvalidVideo, _ffmpeg

DUPLICATE_DISTANCE = 6  # of 64 bits; smaller = only drop truly identical frames
_PTS = re.compile(r"pts_time:\s*([\d.]+)")


@dataclass
class Frame:
    timestamp_s: float
    jpeg: bytes


def dhash(image: bytes) -> int:
    """A 64-bit perceptual 'difference hash': similar pictures give similar bits."""
    with Image.open(io.BytesIO(image)) as img:
        px = list(img.convert("L").resize((9, 8)).getdata())
    bits = 0
    for row in range(8):
        for col in range(8):
            bits = (bits << 1) | (px[row * 9 + col] > px[row * 9 + col + 1])
    return bits


def distance(a: int, b: int) -> int:
    return (a ^ b).bit_count()


def drop_near_duplicates(frames: list[Frame]) -> list[Frame]:
    """Keep a frame only if it differs enough from the last one kept (camera held still = one frame)."""
    kept: list[Frame] = []
    last: int | None = None
    for f in frames:
        h = dhash(f.jpeg)
        if last is None or distance(h, last) > DUPLICATE_DISTANCE:
            kept.append(f)
            last = h
    return kept


def extract_frames(video: Path, every_s: float, max_frames: int) -> list[Frame]:
    with tempfile.TemporaryDirectory() as tmp:
        # Keep the first frame, then one each time `every_s` seconds have passed; showinfo prints
        # each kept frame's real timestamp, which becomes the evidence timestamp.
        select = f"select='isnan(prev_selected_t)+gte(t-prev_selected_t\\,{every_s})'"
        try:
            res = _ffmpeg(
                "-loglevel", "info", "-i", str(video),
                "-vf", f"{select},scale='min(1280,iw)':-2,showinfo", "-fps_mode", "vfr",
                "-frames:v", str(max_frames), "-q:v", "3", str(Path(tmp) / "f%05d.jpg"),
                timeout=600,
            )
        except subprocess.TimeoutExpired as e:
            raise InvalidVideo("Reading frames from this video took too long") from e
        files = sorted(Path(tmp).glob("f*.jpg"))
        times = [float(t) for t in _PTS.findall(res.stderr.decode("utf-8", "replace"))]
        if res.returncode != 0 or not files or len(times) < len(files):
            raise InvalidVideo("Couldn't read frames from this video")
        return [Frame(timestamp_s=round(t, 2), jpeg=p.read_bytes()) for t, p in zip(times, files, strict=False)]
