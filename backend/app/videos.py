"""Check uploaded videos and grab a poster frame, using the ffmpeg bundled with imageio-ffmpeg.

Videos are kept as uploaded; pulling frames for analysis comes with the processing jobs (M4).
"""

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

import imageio_ffmpeg

ALLOWED_CONTAINERS = ("mp4", "mov", "webm", "matroska")
_DURATION = re.compile(r"Duration:\s*(\d+):(\d{2}):(\d{2}(?:\.\d+)?)")
_INPUT = re.compile(r"Input #0, ([\w,]+), from")


class InvalidVideo(ValueError):
    pass


@dataclass
class VideoInfo:
    duration_s: float
    container: str


def _ffmpeg(*args: str, timeout: int = 120) -> subprocess.CompletedProcess[bytes]:
    exe = imageio_ffmpeg.get_ffmpeg_exe()
    return subprocess.run([exe, "-hide_banner", *args], capture_output=True, timeout=timeout, check=False)


def probe_video(path: Path) -> VideoInfo:
    try:
        out = _ffmpeg("-i", str(path), timeout=60).stderr.decode("utf-8", "replace")
    except subprocess.TimeoutExpired as e:
        raise InvalidVideo("This video took too long to read") from e
    m = _INPUT.search(out)
    if not m or "Video:" not in out:
        raise InvalidVideo("This file isn't a video we can read")
    formats = m.group(1).split(",")
    if not any(f in ALLOWED_CONTAINERS for f in formats):
        raise InvalidVideo("Use an MP4, MOV or WebM video")
    d = _DURATION.search(out)
    if d:
        duration = int(d.group(1)) * 3600 + int(d.group(2)) * 60 + float(d.group(3))
    else:
        # Browser recordings (WebM) often have no duration in the header: count it by decoding.
        try:
            _, duration = imageio_ffmpeg.count_frames_and_secs(str(path))
        except Exception as e:
            raise InvalidVideo("This file isn't a video we can read") from e
    if duration <= 0:
        raise InvalidVideo("This video is empty")
    return VideoInfo(duration_s=round(duration, 2), container=formats[0])


def poster_frame(path: Path, duration_s: float) -> bytes:
    """A JPEG of one frame (ffmpeg applies the phone's rotation)."""
    at = min(1.0, duration_s / 2)
    try:
        res = _ffmpeg(
            "-loglevel", "error", "-ss", f"{at:.2f}", "-i", str(path), "-frames:v", "1",
            "-f", "image2pipe", "-vcodec", "mjpeg", "-q:v", "3", "pipe:1",
        )
    except subprocess.TimeoutExpired as e:
        raise InvalidVideo("This video took too long to read") from e
    if res.returncode != 0 or not res.stdout:
        raise InvalidVideo("Couldn't read a frame from this video")
    return res.stdout
