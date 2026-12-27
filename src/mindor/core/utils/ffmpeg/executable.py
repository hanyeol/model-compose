from __future__ import annotations

from typing import Optional, Tuple
from ..shell import run_command
import asyncio, re, shutil

_FFMPEG_VERSION_PATTERN = re.compile(rb"^ffmpeg version\s+[nN]?(\d+)\.(\d+)")

_ffmpeg_version: Optional[Tuple[int, int]] = None
_ffmpeg_version_probed: bool = False
_ffmpeg_version_lock = asyncio.Lock()

def resolve_ffmpeg_executable() -> Optional[str]:
    """Locate an ffmpeg executable.

    Preference order:
      1. `ffmpeg` on PATH (system install)
      2. imageio-ffmpeg's bundled binary (pip wheel), if the package is installed

    Returns the resolved absolute path, or None if neither is available.
    """
    path = shutil.which("ffmpeg")

    if path is not None:
        return path

    try:
        import imageio_ffmpeg
    except ImportError:
        return None

    try:
        return imageio_ffmpeg.get_ffmpeg_exe()
    except (RuntimeError, OSError):
        return None

def is_ffmpeg_available() -> bool:
    """Return True if an ffmpeg executable can be resolved."""
    return resolve_ffmpeg_executable() is not None

async def get_ffmpeg_version() -> Optional[Tuple[int, int]]:
    """Return the (major, minor) version of the resolved ffmpeg, or None
    when the banner can't be parsed (git snapshots like `N-112345-...`).

    Only a failed subprocess probe (missing executable, timeout, non-zero
    exit) is retried on the next call; a successful probe is cached — even
    when the banner itself is unparseable — because rerunning ffmpeg won't
    change the result.
    """
    global _ffmpeg_version, _ffmpeg_version_probed

    if _ffmpeg_version_probed:
        return _ffmpeg_version

    async with _ffmpeg_version_lock:
        if _ffmpeg_version_probed:
            return _ffmpeg_version

        version, probed = await _probe_ffmpeg_version()

        if probed:
            _ffmpeg_version = version
            _ffmpeg_version_probed = True

        return _ffmpeg_version

def resolve_ffprobe_executable() -> Optional[str]:
    """Locate an ffprobe executable.

    Only checks PATH — imageio-ffmpeg does not bundle ffprobe. Users who need
    ffprobe without a system install should `pip install static-ffmpeg` or
    similar and ensure the binary is on PATH.
    """
    return shutil.which("ffprobe")

def is_ffprobe_available() -> bool:
    """Return True if an ffprobe executable can be resolved."""
    return resolve_ffprobe_executable() is not None

async def _probe_ffmpeg_version() -> Tuple[Optional[Tuple[int, int]], bool]:
    """Run `ffmpeg -version` and parse the leading `ffmpeg version <M>.<m>`
    line. Returns (version, reachable): `reachable` is True whenever ffmpeg
    actually responded, so the caller can tell "unparseable banner" apart
    from "no ffmpeg at all" and decide whether to cache."""
    executable = resolve_ffmpeg_executable()

    if executable is None:
        return None, False

    try:
        stdout, _, returncode = await run_command(
            [ executable, "-hide_banner", "-version" ], timeout=5.0,
        )
    except OSError:
        return None, False

    if returncode != 0:
        return None, False

    match = _FFMPEG_VERSION_PATTERN.match(stdout)

    if match is None:
        return None, True

    return (int(match.group(1)), int(match.group(2))), True
