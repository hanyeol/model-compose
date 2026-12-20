from unittest.mock import AsyncMock

import pytest

from mindor.core.utils.ffmpeg import executable


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def probe(monkeypatch):
    command = AsyncMock()
    monkeypatch.setattr(executable, "_ffmpeg_version", None)
    monkeypatch.setattr(executable, "_ffmpeg_version_probed", False)
    monkeypatch.setattr(executable, "resolve_ffmpeg_executable", lambda: "ffmpeg")
    monkeypatch.setattr(executable, "run_command", command)
    return command


@pytest.mark.anyio
@pytest.mark.parametrize("release, version", [
    ("4.4.2-0ubuntu0.22.04.1", (4, 4)),
    ("5.0", (5, 0)),
    ("5.1", (5, 1)),
    ("8.1.1-full_build-www.gyan.dev", (8, 1)),
    ("n4.4.1", (4, 4)),
])
async def test_parses_and_caches_version(probe, release, version):
    probe.return_value = (f"ffmpeg version {release} Copyright".encode(), b"", 0)

    assert await executable.get_ffmpeg_version() == version
    assert await executable.get_ffmpeg_version() == version
    probe.assert_awaited_once()
    assert "-version" in probe.await_args.args[0]


@pytest.mark.anyio
async def test_caches_unparseable_banner(probe):
    probe.return_value = (b"ffmpeg version N-112345-gabcdef Copyright", b"", 0)

    assert await executable.get_ffmpeg_version() is None
    assert await executable.get_ffmpeg_version() is None
    probe.assert_awaited_once()


@pytest.mark.anyio
@pytest.mark.parametrize("failure", [TimeoutError(), (b"", b"error", 1)])
async def test_retries_after_failed_probe(probe, failure):
    probe.side_effect = [failure, (b"ffmpeg version 4.4 Copyright", b"", 0)]

    assert await executable.get_ffmpeg_version() is None
    assert await executable.get_ffmpeg_version() == (4, 4)


@pytest.mark.anyio
async def test_retries_when_executable_missing(monkeypatch):
    monkeypatch.setattr(executable, "_ffmpeg_version", None)
    monkeypatch.setattr(executable, "_ffmpeg_version_probed", False)

    calls = []
    def missing():
        calls.append(1)
        return None
    monkeypatch.setattr(executable, "resolve_ffmpeg_executable", missing)

    assert await executable.get_ffmpeg_version() is None
    assert await executable.get_ffmpeg_version() is None
    assert len(calls) == 2
