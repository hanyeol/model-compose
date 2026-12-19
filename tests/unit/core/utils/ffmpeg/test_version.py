from unittest.mock import AsyncMock

import pytest

from mindor.core.utils.ffmpeg import version


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def probe(monkeypatch):
    command = AsyncMock()
    monkeypatch.setattr(version, "_vfr_flag", None)
    monkeypatch.setattr(version, "resolve_ffmpeg_executable", lambda: "ffmpeg")
    monkeypatch.setattr(version, "run_command", command)
    return command


@pytest.mark.anyio
@pytest.mark.parametrize("release, flag", [
    ("4.4.2-0ubuntu0.22.04.1", "-vsync"),
    ("5.0", "-vsync"),
    ("5.1", "-fps_mode"),
    ("8.1.1-full_build-www.gyan.dev", "-fps_mode"),
    ("N-112345-gabcdef", "-fps_mode"),
])
async def test_resolves_and_caches_vfr_sync_args(probe, release, flag):
    probe.return_value = (f"ffmpeg version {release} Copyright".encode(), b"", 0)

    assert await version.resolve_vfr_sync_args() == [flag, "vfr"]
    assert await version.resolve_vfr_sync_args() == [flag, "vfr"]
    probe.assert_awaited_once()
    assert "-version" in probe.await_args.args[0]


@pytest.mark.anyio
@pytest.mark.parametrize("failure", [TimeoutError(), (b"", b"error", 1)])
async def test_retries_after_failed_probe(probe, failure):
    probe.side_effect = [failure, (b"ffmpeg version 4.4", b"", 0)]

    assert await version.resolve_vfr_sync_args() == ["-fps_mode", "vfr"]
    assert await version.resolve_vfr_sync_args() == ["-vsync", "vfr"]
