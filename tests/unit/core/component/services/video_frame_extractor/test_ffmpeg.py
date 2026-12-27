from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from mindor.core.component.services.video_frame_extractor.drivers import ffmpeg
from mindor.dsl.schema.action import FFmpegVideoFrameExtractorActionConfig
from tests.async_helpers import make_mock_action_owner


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
@pytest.mark.parametrize("flag", ["-vsync", "-fps_mode"])
async def test_build_command_with_vfr_sync_args(monkeypatch, flag):
    monkeypatch.setattr(ffmpeg, "resolve_ffmpeg_executable", lambda: "ffmpeg")
    monkeypatch.setattr(ffmpeg, "build_fps_mode_args", AsyncMock(return_value=[flag, "vfr"]))
    config = FFmpegVideoFrameExtractorActionConfig(video="input.mp4")
    action = ffmpeg.FFmpegVideoFrameExtractorAction(make_mock_action_owner(), config)

    command = await action._build_command(
        video=SimpleNamespace(format="mp4", attrs={}), input_path="input.mp4", start_time=None, end_time=None,
        frame_interval=1, frame_rate=None, keyframe_only=False, max_frame_count=None,
        width=None, height=None, scale_mode=config.scale_mode, alpha_decoder=None,
        hwaccel=None,
    )

    assert command.count("-vsync") + command.count("-fps_mode") == 1
    index = command.index(flag)
    assert command.index("input.mp4") < index < command.index("pipe:1")
    assert command[index + 1] == "vfr"
