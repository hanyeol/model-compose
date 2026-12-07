"""Tests for the PySceneDetect video-scene-detector driver.

Covers:
  - Scene detection behavior (default detector, threshold, schema, errors)
  - Input path resolution (FileStreamResource path / spooled fallback)
  - I/O matrix (single / list input)
"""

import asyncio
import os
import shutil
import subprocess
import tempfile
from collections.abc import AsyncIterator
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from mindor.core.component.context import ComponentActionContext
from mindor.core.foundation.streaming.media import MediaSource, create_media_source
from mindor.core.foundation.streaming.file import FileStreamResource
from mindor.core.foundation.streaming.bytes import BytesStreamResource
from mindor.dsl.schema.action import VideoSceneDetectorActionConfig

from tests.async_helpers import make_mock_action_owner


scenedetect_available = pytest.importorskip("scenedetect", reason="scenedetect not installed")

from mindor.core.component.services.video_scene_detector.drivers.pyscenedetect import (
    PySceneVideoSceneDetectorAction,
)


ffmpeg_required = pytest.mark.skipif(
    shutil.which("ffmpeg") is None, reason="ffmpeg not available on PATH"
)


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture(scope="module")
def sample_video():
    """Single-segment video."""
    path = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False).name
    command = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", "testsrc=duration=2:size=64x48:rate=10",
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        path,
    ]
    try:
        subprocess.run(command, check=True, capture_output=True)
    except subprocess.CalledProcessError as e:
        pytest.skip(f"ffmpeg failed: {e.stderr.decode('utf-8', errors='replace')}")
    yield path
    if os.path.exists(path):
        os.unlink(path)


@pytest.fixture(scope="module")
def multi_scene_video():
    """Three-segment video (red → green → testsrc) with hard cuts. PySceneDetect's content-based
    detector needs enough resolution and duration per segment to register a scene change."""
    path = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False).name
    command = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", "color=c=red:size=320x240:duration=1:rate=24",
        "-f", "lavfi", "-i", "color=c=green:size=320x240:duration=1:rate=24",
        "-f", "lavfi", "-i", "testsrc=duration=1:size=320x240:rate=24",
        "-filter_complex", "[0:v][1:v][2:v]concat=n=3:v=1:a=0",
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        path,
    ]
    try:
        subprocess.run(command, check=True, capture_output=True)
    except subprocess.CalledProcessError as e:
        pytest.skip(f"ffmpeg failed: {e.stderr.decode('utf-8', errors='replace')}")
    yield path
    if os.path.exists(path):
        os.unlink(path)


def _make_context(video_value: Any) -> ComponentActionContext:
    ctx = MagicMock(spec=ComponentActionContext)
    ctx.cancellation_token = None
    sources: dict = {}

    def register_source(key: str, value: Any, scope: Any = None) -> None:
        sources[key] = value
    ctx.register_source = MagicMock(side_effect=register_source)

    async def render_variable(value, **kwargs):
        if isinstance(value, str):
            if value == "${result[]}":
                return sources.get("result[]")
            if value == "${result}":
                return sources.get("result")
        return value

    def resolve_one(value):
        if isinstance(value, MediaSource):
            return value
        if isinstance(value, str):
            return create_media_source(FileStreamResource(value))
        return create_media_source(value)

    async def render_video(_value):
        if isinstance(video_value, list):
            return [resolve_one(v) for v in video_value]
        return resolve_one(video_value)

    ctx.render_variable = AsyncMock(side_effect=render_variable)
    ctx.render_video = AsyncMock(side_effect=render_video)

    async def render_scalar(value, cast, default=None):
        if value is None:
            return default
        if isinstance(cast, str):
            from mindor.core.foundation.variable.time import parse_time
            from mindor.core.foundation.variable.size import parse_size
            from mindor.core.foundation.variable.decimal import parse_decimal
            from mindor.core.foundation.variable.color import parse_color
            parsers = {
                "time": parse_time,
                "size": parse_size,
                "decimal": parse_decimal,
                "color": parse_color,
            }
            return parsers[cast](value)
        return cast(value)

    ctx.render_scalar = AsyncMock(side_effect=render_scalar)
    return ctx


def _make_config(output: Any = None, **kwargs) -> VideoSceneDetectorActionConfig:
    payload = {"video": "<placeholder>", **kwargs}
    if output is not None:
        payload["output"] = output
    return VideoSceneDetectorActionConfig(**payload)


@ffmpeg_required
class TestPySceneDetector:
    """End-to-end scene detection behavior."""

    @pytest.mark.anyio
    async def test_result_schema(self, sample_video):
        config = _make_config()
        ctx = _make_context(sample_video)

        result = await PySceneVideoSceneDetectorAction(make_mock_action_owner(), config).run(ctx)

        assert isinstance(result, list)
        for scene in result:
            assert isinstance(scene, dict)

    @pytest.mark.anyio
    async def test_scene_entry_schema(self, multi_scene_video):
        config = _make_config()
        ctx = _make_context(multi_scene_video)

        result = await PySceneVideoSceneDetectorAction(make_mock_action_owner(), config).run(ctx)

        # Multi-scene fixture should yield at least one scene with all fields populated.
        assert len(result) >= 1
        scene = result[0]
        for key in ("index", "start_time", "end_time", "start_frame", "end_frame", "duration"):
            assert key in scene, f"missing field: {key}"
        assert isinstance(scene["index"], int)
        assert isinstance(scene["start_frame"], int)
        assert isinstance(scene["end_frame"], int)

    @pytest.mark.anyio
    async def test_detects_multiple_scenes(self, multi_scene_video):
        config = _make_config()
        ctx = _make_context(multi_scene_video)

        result = await PySceneVideoSceneDetectorAction(make_mock_action_owner(), config).run(ctx)

        # Hard cut between solid color and testsrc.
        assert len(result) >= 2

    @pytest.mark.anyio
    async def test_content_detector(self, multi_scene_video):
        config = _make_config(detector="content")
        ctx = _make_context(multi_scene_video)

        result = await PySceneVideoSceneDetectorAction(make_mock_action_owner(), config).run(ctx)

        assert isinstance(result, list)
        assert len(result) >= 1


@ffmpeg_required
class TestInputPathResolution:
    """Verify input strategies: file path / spooled fallback."""

    @pytest.mark.anyio
    async def test_file_stream_resource_uses_path_directly(self, sample_video):
        source = MediaSource(FileStreamResource(sample_video))
        config = _make_config()
        ctx = _make_context(source)

        result = await PySceneVideoSceneDetectorAction(make_mock_action_owner(), config).run(ctx)

        assert isinstance(result, list)

    @pytest.mark.anyio
    async def test_bytes_input_is_spooled(self, sample_video):
        with open(sample_video, "rb") as f:
            data = f.read()
        source = MediaSource(BytesStreamResource(data), format="mp4")
        config = _make_config()
        ctx = _make_context(source)

        result = await PySceneVideoSceneDetectorAction(make_mock_action_owner(), config).run(ctx)

        assert isinstance(result, list)

    @pytest.mark.anyio
    async def test_spooled_temp_file_is_cleaned_up(self, sample_video, monkeypatch):
        with open(sample_video, "rb") as f:
            data = f.read()
        source = MediaSource(BytesStreamResource(data), format="mp4")
        config = _make_config()
        ctx = _make_context(source)

        spooled_paths: list[str] = []
        from mindor.core.component.action import media as media_mod
        original_save = media_mod.save_stream_to_temporary_file

        async def tracking_save(stream, ext):
            path = await original_save(stream, ext)
            spooled_paths.append(path)
            return path

        monkeypatch.setattr(media_mod, "save_stream_to_temporary_file", tracking_save)

        await PySceneVideoSceneDetectorAction(make_mock_action_owner(), config).run(ctx)

        assert spooled_paths, "expected at least one spooled temp file"
        for path in spooled_paths:
            assert not os.path.exists(path), f"spooled file leaked: {path}"


@ffmpeg_required
class TestSingleInput:
    """I/O matrix: single input."""

    @pytest.mark.anyio
    async def test_no_output_returns_single_list(self, sample_video):
        config = _make_config()
        ctx = _make_context(sample_video)

        result = await PySceneVideoSceneDetectorAction(make_mock_action_owner(), config).run(ctx)

        assert isinstance(result, list)


@ffmpeg_required
class TestListInput:
    """I/O matrix: list input."""

    @pytest.mark.anyio
    async def test_list_returns_list_of_lists(self, sample_video):
        config = _make_config()
        ctx = _make_context([sample_video, sample_video])

        result = await PySceneVideoSceneDetectorAction(make_mock_action_owner(), config).run(ctx)

        assert isinstance(result, list)
        assert len(result) == 2
        assert all(isinstance(r, list) for r in result)


@ffmpeg_required
class TestStreamOutput:
    """Under the new model `${result[]}` no longer forces stream mode; scene_detector's
    unit result is always a Dict (not AsyncIterable), so AsyncIterator output never appears."""

    @pytest.mark.anyio
    async def test_stream_output_template_no_longer_triggers_stream_mode(self, sample_video):
        config = _make_config(output="${result[]}")
        ctx = _make_context([sample_video, sample_video])

        result = await PySceneVideoSceneDetectorAction(make_mock_action_owner(), config).run(ctx)

        assert not isinstance(result, AsyncIterator)
