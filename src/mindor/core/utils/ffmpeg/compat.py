from __future__ import annotations

from typing import List
from .executable import get_ffmpeg_version

async def resolve_vfr_sync_args() -> List[str]:
    """Pick the variable-frame-rate sync flag compatible with the installed
    ffmpeg: `-fps_mode vfr` on 5.1+, `-vsync vfr` on older builds.

    Unknown versions (git snapshots, failed probes) default to `-fps_mode`
    because recent ffmpeg rejects `-vsync` outright, while older builds
    that don't know `-fps_mode` are increasingly rare.
    """
    version = await get_ffmpeg_version()

    if version is not None and version < (5, 1):
        return [ "-vsync", "vfr" ]

    return [ "-fps_mode", "vfr" ]
