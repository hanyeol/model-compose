from unittest.mock import AsyncMock

import pytest

from mindor.core.utils.ffmpeg import compat


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
@pytest.mark.parametrize("version, expected", [
    ((4, 4), ["-vsync", "vfr"]),
    ((5, 0), ["-vsync", "vfr"]),
    ((5, 1), ["-fps_mode", "vfr"]),
    ((8, 1), ["-fps_mode", "vfr"]),
    (None, ["-fps_mode", "vfr"]),
])
async def test_selects_vfr_sync_flag_by_version(monkeypatch, version, expected):
    monkeypatch.setattr(compat, "get_ffmpeg_version", AsyncMock(return_value=version))

    assert await compat.resolve_vfr_sync_args() == expected
