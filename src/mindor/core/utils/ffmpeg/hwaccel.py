from __future__ import annotations

from typing import List, Optional, Tuple
from dataclasses import dataclass
from .executable import resolve_ffmpeg_executable
from ..shell import run_command
import asyncio

_hwaccels_cache: Optional[frozenset] = None
_hwaccels_lock = asyncio.Lock()

# Preference order for `device=auto` resolution. cuda first because it's the
# backend the issue (#164) measured: 8K/4K AV1 on consumer NVIDIA GPUs.
_AUTO_PREFERENCE: Tuple[str, ...] = ("cuda", "videotoolbox", "qsv", "vaapi")

@dataclass
class HWAccel:
    """Resolved hardware acceleration plan — everything a driver needs to
    build HW-aware ffmpeg commands without passing name/index pairs around."""
    name: str
    device_index: Optional[str]

    def input_args(self) -> List[str]:
        """ffmpeg flags that go before `-i` to enable hardware decoding.

        `-hwaccel_output_format` keeps decoded frames in GPU memory so
        downstream filters like `scale_cuda` can consume them without a
        round-trip through system RAM — the main reason this path is worth
        it for 8K/4K sources.
        """
        args: List[str] = [ "-hwaccel", self.name ]

        if self.device_index is not None:
            args.extend([ "-hwaccel_device", self.device_index ])

        args.extend([ "-hwaccel_output_format", self.name ])

        return args

    def scale_filter(self) -> str:
        """ffmpeg filter name for resizing on this HW backend.

        `scale_cuda` operates on CUDA frames; software pipelines use `scale`.
        """
        if self.name == "cuda":
            return "scale_cuda"

        return "scale"

async def resolve_hwaccel(device: Optional[str]) -> Optional[HWAccel]:
    """Resolve a raw device string into a usable HWAccel plan, or None when
    the action should stay on the CPU path.

    - None, empty, or "cpu" -> None
    - "auto" -> the first available hwaccel from the preference list, or
      None if ffmpeg reports none
    - "cuda" / "cuda:0" -> HWAccel(name="cuda", device_index="0" | None)
    """
    if device is None:
        return None

    device = device.strip().lower()

    if device in ("", "cpu"):
        return None

    name, _, index = device.partition(":")

    if name == "auto":
        available = await _query_available_hwaccels()

        for candidate in _AUTO_PREFERENCE:
            if candidate in available:
                return HWAccel(name=candidate, device_index=index or None)

        return None

    return HWAccel(name=name, device_index=index or None)

async def _query_available_hwaccels() -> frozenset:
    global _hwaccels_cache

    if _hwaccels_cache is not None:
        return _hwaccels_cache

    async with _hwaccels_lock:
        if _hwaccels_cache is None:
            _hwaccels_cache = await _probe_hwaccels()

    return _hwaccels_cache

async def _probe_hwaccels() -> frozenset:
    """Run `ffmpeg -hwaccels` and parse the backend names it prints.
    Returns an empty set when ffmpeg is missing, times out, or exits
    non-zero — the caller treats that as "no HW available"."""
    executable = resolve_ffmpeg_executable()

    if executable is None:
        return frozenset()

    try:
        stdout, _, returncode = await run_command(
            [ executable, "-hide_banner", "-hwaccels" ],
            timeout=5.0,
        )
    except Exception:
        return frozenset()

    if returncode != 0:
        return frozenset()

    # ffmpeg prints "Hardware acceleration methods:\n<name>\n<name>..."
    lines = stdout.decode("utf-8", errors="replace").splitlines()

    return frozenset(line.strip() for line in lines[1:] if line.strip())
