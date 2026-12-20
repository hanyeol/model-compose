from __future__ import annotations

from typing import List
from .executable import get_ffmpeg_version

async def build_fps_mode_args(value: str) -> List[str]:
    """Pair ffmpeg's frame-rate sync option with the given value, using the
    flag name compatible with the installed ffmpeg: `-fps_mode` on 5.1+,
    `-vsync` on older builds.

    Unknown versions (git snapshots, failed probes) default to `-fps_mode`
    because recent ffmpeg rejects `-vsync` outright, while older builds
    that don't know `-fps_mode` are increasingly rare.
    """
    version = await get_ffmpeg_version()

    if version is not None and version < (5, 1):
        return [ "-vsync", value ]

    return [ "-fps_mode", value ]
