from __future__ import annotations

from typing import List, Optional
from .executable import resolve_ffmpeg_executable
from ..shell import run_command
import asyncio
import re

_vfr_flag: Optional[str] = None
_vfr_lock = asyncio.Lock()

async def resolve_vfr_sync_args() -> List[str]:
    """Use -fps_mode for unknown versions and retry failed probes next time."""
    global _vfr_flag

    if _vfr_flag is None:
        async with _vfr_lock:
            if _vfr_flag is None:
                _vfr_flag = await _probe_vfr_flag()

    return [ _vfr_flag or "-fps_mode", "vfr" ]

async def _probe_vfr_flag() -> Optional[str]:
    executable = resolve_ffmpeg_executable()

    if executable is None:
        return None

    try:
        stdout, _, returncode = await run_command(
            [ executable, "-hide_banner", "-version" ], timeout=5.0,
        )
    except OSError:
        return None

    if returncode != 0:
        return None

    # FFmpeg 5.1 deprecated -vsync in favor of -fps_mode.
    match = re.match(rb"^ffmpeg version\s+[nN]?(\d+)\.(\d+)", stdout.strip())
    if match and (int(match[1]), int(match[2])) < (5, 1):
        return "-vsync"

    return "-fps_mode"
