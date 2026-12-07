"""Regression tests for the shape of streaming chunks emitted by
YoloObjectTrackingTaskAction. Segment fields must live at the top of the chunk
(flat), matching the non-streaming `tracks[i].segments[j]` element and the
sibling `track` / `detection` chunk shapes."""

from __future__ import annotations

from typing import Any, Dict

from mindor.core.component.services.model.tasks.object_tracking.custom.ultralytics import (
    YoloObjectTrackingTaskAction,
)

from tests.async_helpers import make_mock_action_owner


def _params(**overrides) -> Dict[str, Any]:
    base = {
        "return_track_image":    False,
        "crop_margin_ratio":  0.0,
    }
    base.update(overrides)
    return base


def _tracked_segment(score: float = 0.9) -> Dict[str, Any]:
    return {
        "start":       1.0,
        "end":         2.5,
        "frame_count": 4,
        "best_object": {
            "score":        score,
            "label":        "car",
            "label_id":     2,
            "bounding_box": (10, 20, 110, 220),
        },
    }


class TestSegmentChunkIsFlat:
    def test_segment_chunk_has_no_nested_segment_key(self):
        action = YoloObjectTrackingTaskAction.__new__(YoloObjectTrackingTaskAction)
        action.owner = make_mock_action_owner()
        chunk = action._build_segment_chunk(3, _tracked_segment(), _params())

        assert "segment" not in chunk

    def test_segment_chunk_carries_expected_flat_fields(self):
        action = YoloObjectTrackingTaskAction.__new__(YoloObjectTrackingTaskAction)
        action.owner = make_mock_action_owner()
        chunk = action._build_segment_chunk(3, _tracked_segment(score=0.77), _params())

        assert chunk["type"] == "segment"
        assert chunk["track_id"] == 3
        assert chunk["start_time"] == "00:00:01.000"
        assert chunk["end_time"] == "00:00:02.500"
        assert chunk["duration"] == "00:00:01.500"
        assert chunk["frame_count"] == 4
        assert chunk["label"] == "car"
        assert chunk["label_id"] == 2
        assert chunk["score"] == 0.77
        assert chunk["bounding_box"] == { "x": 10, "y": 20, "width": 100, "height": 200 }
