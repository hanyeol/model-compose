from unittest.mock import AsyncMock

import pytest

from mindor.core.utils.ffmpeg import compat


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
@pytest.mark.parametrize("version, expected_flag", [
    ((4, 4), "-vsync"),
    ((5, 0), "-vsync"),
    ((5, 1), "-fps_mode"),
    ((8, 1), "-fps_mode"),
    (None, "-fps_mode"),
])
async def test_selects_version_compatible_flag(monkeypatch, version, expected_flag):
    monkeypatch.setattr(compat, "get_ffmpeg_version", AsyncMock(return_value=version))

    assert await compat.build_fps_mode_args("vfr") == [expected_flag, "vfr"]


@pytest.mark.anyio
@pytest.mark.parametrize("value", ["vfr", "cfr", "passthrough", "drop", "auto"])
async def test_passes_value_through(monkeypatch, value):
    monkeypatch.setattr(compat, "get_ffmpeg_version", AsyncMock(return_value=(5, 1)))

    assert await compat.build_fps_mode_args(value) == ["-fps_mode", value]
