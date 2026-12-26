from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Optional, Dict, List, Any, Callable
from collections.abc import AsyncIterable, AsyncIterator
from mindor.dsl.schema.component import ModelComponentConfig, ModelConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, InsightfaceFaceTrackingModelActionConfig
from mindor.core.foundation.package.onnxruntime import get_onnxruntime_distributions
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.variable.array import ArrayValue
from mindor.core.foundation.variable.image import ImageArrayValue
from mindor.core.utils.iterators import async_zip
from mindor.core.utils.time import format_timecode
from mindor.core.logger import logging
from ..common import FaceTrackingTaskAction, FaceEmbedding
from ....base import ComponentActionContext, ModelTaskDriver
from ....utils.onnxruntime import resolve_onnx_providers
from PIL import Image as PILImage
from functools import partial
import os, shutil

if TYPE_CHECKING:
    from insightface.app import FaceAnalysis
    from insightface.app.common import Face
    import numpy as np

    # Per-frame image_source extractor passed into clustering. Binds the frame's
    # numpy buffer and padding into a closure so the tracking path never touches
    # the raw ndarray; the callback is only valid for the duration of its
    # originating `_track_frame` call and must not be stashed on any track state.
    ExtractImageSourceCallable = Callable[[Tuple[int, int, int, int]], Tuple[Optional[np.ndarray], Tuple[int, int]]]

class InsightfaceFaceTrackingTaskAction(FaceTrackingTaskAction):
    config: InsightfaceFaceTrackingModelActionConfig
    driver: InsightfaceFaceTrackingTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: InsightfaceFaceTrackingModelActionConfig,
        driver: InsightfaceFaceTrackingTaskDriver,
        model: FaceAnalysis,
        ctx_id: int
    ):
        super().__init__(owner, config, driver)

        self.model: FaceAnalysis = model
        self.ctx_id: int = ctx_id

        self._prepared: bool = False

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        return_gender_age   = await context.render_scalar(self.config.return_gender_age, bool)
        detection_threshold = await context.render_scalar(self.config.params.detection_threshold, float)
        detection_size      = await context.render_variable(self.config.params.detection_size)

        if not 0.0 <= detection_threshold <= 1.0:
            raise ValueError(f"'detection_threshold' must be between 0.0 and 1.0, got {detection_threshold}")

        if not isinstance(detection_size, (list, tuple)) or len(detection_size) != 2:
            raise ValueError(f"'detection_size' must be a (width, height) pair, got {detection_size!r}")

        params.update({
            "return_gender_age":   return_gender_age,
            "detection_threshold": detection_threshold,
            "detection_size":      (int(detection_size[0]), int(detection_size[1])),
        })

        return params

    async def _track_batch(
        self,
        frames: List[ImageArrayValue],
        timestamps: Optional[List[ArrayValue]],
        offsets: List[float],
        frame_rate: float,
        streaming: bool,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Union[Dict[str, Any], AsyncIterable[Dict[str, Any]]]]:
        results: List[Union[Dict[str, Any], AsyncIterable[Dict[str, Any]]]] = []

        for index in range(len(frames)):
            results.append(await self._track(
                frames[index],
                timestamps[index] if timestamps is not None else None,
                offsets[index],
                frame_rate,
                streaming,
                params,
                cancellation_token,
            ))

        return results

    async def _track(
        self,
        frames: ImageArrayValue,
        timestamps: Optional[ArrayValue],
        offset: float,
        frame_rate: float,
        streaming: bool,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> Union[Dict[str, Any], AsyncIterable[Dict[str, Any]]]:
        """Track faces across one video's frames. Streaming mode returns an
        async iterator of per-frame/per-segment/done events; non-streaming
        mode runs to completion and returns the assembled result dict."""
        if streaming:
            return self._stream_tracks(frames, timestamps, offset, frame_rate, params, cancellation_token)

        return await self._collect_tracks(frames, timestamps, offset, frame_rate, params, cancellation_token)

    async def _collect_tracks(
        self,
        frames: ImageArrayValue,
        timestamps: Optional[ArrayValue],
        offset: float,
        frame_rate: float,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> Dict[str, Any]:
        cluster_tracks: Dict[int, Dict[str, Any]] = {}
        centroids_state: Dict[str, Any] = { "centroids": [], "counts": [] }
        tracked_frames: List[Dict[str, Any]] = []
        frame_period = 1.0 / frame_rate if frame_rate else 0.0
        frame_count = 0

        need_image_source = params["return_track_image"] or params["return_detection_image"]

        def _track_frame(image: PILImage.Image, timestamp: float, frame_period: float) -> Dict[str, Any]:
            faces, image_cv = self._detect_faces_in_frame(image, params)
            extract_image_source = self._image_source_extractor(image_cv, params) if need_image_source else None
            tracked_faces, _ = self._cluster_faces(
                faces,
                timestamp,
                frame_period,
                centroids_state,
                cluster_tracks,
                params,
                extract_image_source,
            )

            tracked_frame: Dict[str, Any] = {
                "number":        frame_count + 1,
                "timestamp":     timestamp,
                "tracked_faces": tracked_faces,
            }

            if params["return_frame_image"]:
                tracked_frame["image"] = image

            return tracked_frame

        previous_frame_timestamp: Optional[float] = None

        async for image, timestamp in async_zip(frames, timestamps):
            if cancellation_token is not None and cancellation_token.is_cancelled():
                break

            if timestamp is not None:
                timestamp = float(timestamp)

                if previous_frame_timestamp is not None:
                    frame_period = timestamp - previous_frame_timestamp
            else:
                timestamp = offset + frame_count / frame_rate

            previous_frame_timestamp = timestamp
            tracked_frame = await self._run_in_executor(_track_frame, image, timestamp, frame_period)
            frame_count += 1

            if params["return_detections"]:
                tracked_frames.append(tracked_frame)

        if params["return_detections"]:
            self._interpolate_missing_faces(tracked_frames, params["merge_gap"], params["max_track_distance"])

        # Flush any still-open `current` segment so every segment is
        # visible to the result builder.
        for track in cluster_tracks.values():
            if track["current"] is not None:
                track["segments"].append(track["current"])
                track["current"] = None

        logging.debug(f"InsightFace face tracking: {frame_count} frames at offset {offset:.3f}s")

        return await self._run_in_executor(self._build_tracking_result, cluster_tracks, centroids_state, frame_count, tracked_frames, params)

    async def _stream_tracks(
        self,
        frames: ImageArrayValue,
        timestamps: Optional[ArrayValue],
        offset: float,
        frame_rate: float,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> AsyncIterator[Dict[str, Any]]:
        cluster_tracks: Dict[int, Dict[str, Any]] = {}
        centroids_state: Dict[str, Any] = { "centroids": [], "counts": [] }
        max_track_distance = params["max_track_distance"]
        merge_gap = params["merge_gap"]
        frame_period = 1.0 / frame_rate if frame_rate else 0.0
        frame_count = 0

        # Frame chunk emission is delayed by `merge_gap` so that a detection in
        # a later frame can back-fill missing detections in the frames between
        # (linear bounding-box interpolation per cluster). Segment/track/idle
        # chunks still flow at their original moment — consumers that only care
        # about frames (e.g. face-mosaic) see the interpolated stream, and
        # consumers that mix chunk types accept that segment/track chunks may
        # precede their same-timestamp frame chunk.
        pending_frames: List[Dict[str, Any]] = []
        last_face_by_cluster: Dict[int, Tuple[float, Dict[str, Any]]] = {}

        need_image_source = params["return_track_image"] or params["return_detection_image"]

        def _track_frame(image: PILImage.Image, timestamp: float) -> Dict[str, Any]:
            faces, image_cv = self._detect_faces_in_frame(image, params)
            extract_image_source = self._image_source_extractor(image_cv, params) if need_image_source else None
            tracked_faces, tracked_segments = self._cluster_faces(
                faces,
                timestamp,
                frame_period,
                centroids_state,
                cluster_tracks,
                params,
                extract_image_source,
            )

            tracked_frame: Dict[str, Any] = {
                "number":            frame_count + 1,
                "timestamp":         timestamp,
                "tracked_faces":     tracked_faces,
                "tracked_segments":  tracked_segments,
                "interpolated_faces": [],
            }

            if params["return_frame_image"]:
                tracked_frame["image"] = image

            return tracked_frame

        def _flush_ready_frames(force: bool) -> List[Dict[str, Any]]:
            ready: List[Dict[str, Any]] = []

            if not pending_frames:
                return ready

            cutoff = pending_frames[-1]["timestamp"] - merge_gap - frame_period - 1e-6

            while pending_frames:
                pending_frame = pending_frames[0]

                if not force and pending_frame["timestamp"] > cutoff:
                    break

                pending_frames.pop(0)
                pending_frame["tracked_faces"] = pending_frame["tracked_faces"] + pending_frame["interpolated_faces"]
                del pending_frame["interpolated_faces"]
                ready.append(pending_frame)

            return ready

        previous_frame_timestamp: Optional[float] = None

        async for image, timestamp in async_zip(frames, timestamps):
            if cancellation_token is not None and cancellation_token.is_cancelled():
                break

            if timestamp is not None:
                timestamp = float(timestamp)
                if previous_frame_timestamp is not None:
                    frame_period = timestamp - previous_frame_timestamp
            else:
                timestamp = offset + frame_count / frame_rate

            previous_frame_timestamp = timestamp
            tracked_frame = await self._run_in_executor(_track_frame, image, timestamp)
            frame_count += 1

            # Fill gaps for every cluster that got a fresh detection this frame
            # and had a prior detection within `merge_gap`. The prior/current
            # pair anchors the linear interpolation across the pending frames
            # in between.
            if params["return_detections"]:
                for face, cluster_id in tracked_frame["tracked_faces"]:
                    last_face = last_face_by_cluster.get(cluster_id)

                    if last_face is not None:
                        prev_timestamp, prev_face = last_face

                        if timestamp - prev_timestamp <= merge_gap + frame_period + 1e-6:
                            self._interpolate_between_faces(
                                pending_frames,
                                0,
                                len(pending_frames),
                                cluster_id,
                                prev_timestamp,
                                prev_face,
                                timestamp,
                                face,
                                frame_period,
                                max_track_distance,
                            )

                    last_face_by_cluster[cluster_id] = (timestamp, face)

                pending_frames.append(tracked_frame)

                for ready_frame in _flush_ready_frames(force=False):
                    yield self._build_detection_chunk(ready_frame, params)

            if params["return_tracks"]:
                for cluster_id, segment in tracked_frame["tracked_segments"]:
                    yield self._build_segment_chunk(cluster_id, segment, params)

                # Any cluster we didn't touch this frame whose gap now exceeds
                # `merge_gap` is idle: seal its still-open segment and emit a
                # track chunk. The `emitted` flag keeps us from re-emitting a
                # long-idle cluster every frame — a fresh detection resets it
                # in `_add_face_to_track` so the next idle period fires again.
                idle_track_chunks = self._sweep_idle_tracks(cluster_tracks, centroids_state, timestamp, frame_period, merge_gap, params)

                for cluster_id, segment_chunk, track_chunk in idle_track_chunks:
                    if segment_chunk is not None:
                        yield segment_chunk

                    yield track_chunk

        if params["return_detections"]:
            for ready_frame in _flush_ready_frames(force=True):
                yield self._build_detection_chunk(ready_frame, params)

        # Final flush: seal every still-open segment and emit any track that
        # hasn't been announced yet (including clusters that never went idle).
        if params["return_tracks"]:
            for cluster_id, segment_chunk, track_chunk in self._flush_remaining_tracks(cluster_tracks, centroids_state, params):
                if segment_chunk is not None:
                    yield segment_chunk

                yield track_chunk
        else:
            for track in cluster_tracks.values():
                if track["current"] is not None:
                    track["segments"].append(track["current"])
                    track["current"] = None

        logging.debug(f"InsightFace face tracking (streaming): {frame_count} frames at offset {offset:.3f}s")

        if params["return_metadata"]:
            yield { "type": "metadata", "frame_count": frame_count }

    def _detect_faces_in_frame(self, image: PILImage.Image, params: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], np.ndarray]:
        import numpy as np
        import cv2

        if not self._prepared:
            self.model.prepare(ctx_id=self.ctx_id, det_size=params["detection_size"], det_thresh=params["detection_threshold"])
            self._prepared = True

        image_cv = cv2.cvtColor(np.array(image.convert("RGB")), cv2.COLOR_RGB2BGR)
        detections = self.model.get(image_cv)

        faces = self._build_detected_faces(detections, params["return_gender_age"])

        return faces, image_cv

    def _cluster_faces(
        self,
        faces: List[Dict[str, Any]],
        timestamp: float,
        frame_period: float,
        centroids_state: Dict[str, Any],
        cluster_tracks: Dict[int, Dict[str, Any]],
        params: Dict[str, Any],
        extract_image_source: Optional[ExtractImageSourceCallable] = None,
    ) -> Tuple[List[Tuple[Dict[str, Any], int]], List[Tuple[int, Dict[str, Any]]]]:
        import numpy as np

        max_detection_count_per_frame = params["max_detection_count_per_frame"]
        similarity_threshold          = params["similarity_threshold"]
        min_face_size                 = params["min_face_size"]
        max_track_distance            = params["max_track_distance"]
        crop_margin_ratio             = params["crop_margin_ratio"]
        bounding_box_smoothing        = params["bounding_box_smoothing"]
        merge_gap                     = params["merge_gap"]
        rejoin_gap                    = params["rejoin_gap"]

        candidates = self._filter_faces(faces, min_face_size, max_detection_count_per_frame)
        centroids: List[np.ndarray] = centroids_state["centroids"]
        counts: List[int] = centroids_state["counts"]

        # Score every (face, cluster) pair up front, then bind them in descending
        # order so a strong match wins its cluster regardless of detection order.
        # The ranking key blends embedding similarity with a small overlap term
        # (`tie_margin * overlap`). Since overlap ∈ [0, 1], the term can only
        # flip the order of two pairs whose raw similarity gap is smaller than
        # `tie_margin` — i.e. a near-tie defers to spatial overlap with no
        # bucket-boundary discontinuities. A cluster whose last detection is
        # older than `rejoin_gap` is dropped from rejoin candidacy entirely so
        # low-quality embeddings can't glue far-apart faces into one track on
        # similarity alone.
        tie_margin: float = 0.05

        embeddings: List[np.ndarray] = []

        for face in candidates:
            embedding = face["embedding"]
            embeddings.append(embedding / (np.linalg.norm(embedding) + 1e-12))

        face_cluster_scores: List[Tuple[float, int, int]] = []

        for face_index, embedding in enumerate(embeddings):
            face_bbox = candidates[face_index]["bounding_box"]

            for cluster_id, centroid in enumerate(centroids):
                similarity = float(np.dot(embedding, centroid))

                if similarity < similarity_threshold:
                    continue

                track = cluster_tracks.get(cluster_id)
                last_bounding_box = track.get("last_bbox") if track else None
                last_seen = track.get("last_seen") if track else None

                if last_seen is not None and timestamp - last_seen > rejoin_gap + frame_period + 1e-6:
                    continue

                # A cluster whose last detection is farther than `max_track_distance`
                # face-sizes away can't be the same person — reject the pair outright so the
                # face falls through to a new cluster instead of hijacking this one.
                if last_bounding_box is not None and max_track_distance > 0.0:
                    face_size = max(face_bbox[2] - face_bbox[0], face_bbox[3] - face_bbox[1])

                    if self._bounding_box_center_distance(face_bbox, last_bounding_box) > max_track_distance * face_size:
                        continue

                overlap = 0.0 if last_bounding_box is None else self._bounding_box_overlap(face_bbox, last_bounding_box)
                face_cluster_scores.append((similarity + tie_margin * overlap, face_index, cluster_id))

        # Sort by blended score, descending. Do NOT let face_index / cluster_id
        # influence the order on true ties — a plain reverse-tuple sort would
        # prefer higher indices, which is not a meaningful tie-break.
        face_cluster_scores.sort(key=lambda p: -p[0])

        face_cluster: Dict[int, int] = {}
        used_clusters: set = set()

        for _, face_index, cluster_id in face_cluster_scores:
            if face_index in face_cluster or cluster_id in used_clusters:
                continue

            face_cluster[face_index] = cluster_id
            used_clusters.add(cluster_id)

        tracked_faces: List[Tuple[Dict[str, Any], int]] = []
        tracked_segments: List[Tuple[int, Dict[str, Any]]] = []

        for face_index, face in enumerate(candidates):
            embedding = embeddings[face_index]
            cluster_id = face_cluster.get(face_index, -1)

            if cluster_id >= 0:
                count = counts[cluster_id]
                updated = (centroids[cluster_id] * count + embedding) / (count + 1)
                centroids[cluster_id] = updated / (np.linalg.norm(updated) + 1e-12)
                counts[cluster_id] += 1
            else:
                centroids.append(embedding.copy())
                counts.append(1)
                cluster_id = len(centroids) - 1

            face, tracked_segment = self._add_face_to_track(
                cluster_tracks,
                cluster_id,
                timestamp,
                face,
                merge_gap,
                frame_period,
                crop_margin_ratio,
                bounding_box_smoothing,
                extract_image_source,
                stash_image_source=bool(params["return_detection_image"]),
            )

            if tracked_segment is not None:
                tracked_segments.append((cluster_id, tracked_segment))

            tracked_faces.append((face, cluster_id))

        return tracked_faces, tracked_segments

    def _filter_faces(
        self,
        faces: List[Dict[str, Any]],
        min_face_size: int,
        max_detection_count_per_frame: int
    ) -> List[Dict[str, Any]]:
        if min_face_size > 0:
            faces = [ face for face in faces if self._bounding_box_meets_min_size(face["bounding_box"], min_face_size) ]

        if max_detection_count_per_frame > 0 and len(faces) > max_detection_count_per_frame:
            faces = sorted(faces, key=lambda face: face["score"], reverse=True)[:max_detection_count_per_frame]

        return faces

    def _add_face_to_track(
        self,
        cluster_tracks: Dict[int, Dict[str, Any]],
        cluster_id: int,
        timestamp: float,
        face: Dict[str, Any],
        merge_gap: float,
        frame_period: float,
        crop_margin_ratio: float,
        bounding_box_smoothing: Optional[float],
        extract_image_source: Optional[ExtractImageSourceCallable] = None,
        stash_image_source: bool = False,
    ) -> Tuple[Dict[str, Any], Optional[Dict[str, Any]]]:
        """Fold a new detection into its cluster's segment history. The
        cluster's `current` segment is extended if this frame is within one
        frame period plus `merge_gap` of the previous one; otherwise the
        current segment is sealed into `segments` and a fresh one starts. The
        frame-period baseline means `merge_gap` measures how long a person may
        go undetected before the segment is split, not how far apart two
        detections may be — consecutive frames always merge, so `merge_gap=0`
        does what a user naïvely expects. Only the highest-scoring frame's
        image is retained per segment, so memory scales with the number of
        segments rather than the number of frames.

        The face crop is materialized here (lazily) rather than up-front in
        `_build_detected_faces`, so frames that never become a segment's best
        never pay the crop / PIL-conversion cost. `extract_image_source` runs after
        smoothing to stash a bbox-sized sub-crop around the final (post-smoothing)
        box; stashing before smoothing would need a wider margin to absorb drift
        and could still clip under fast motion.

        When `bounding_box_smoothing` is set and this detection extends the
        current segment, the face's bounding box is EMA-blended with the
        track's previous box to dampen per-frame jitter; a new segment starts
        fresh so a re-detected person doesn't drag the box from an earlier
        appearance. The blended box also updates `last_bounding_box`, so downstream
        tie-break/overlap checks see the smoothed position.

        Returns `(face, segment)`: `face` is the detection dict with its
        bounding box possibly replaced by the smoothed value, and `segment`
        is the segment this detection just closed off (or None when the
        detection only extended the current segment). Streaming callers use
        the segment return value to emit segment events; batch callers can
        ignore it since `track["segments"]` accumulates the same data."""
        track = cluster_tracks.setdefault(cluster_id, {
            "segments": [],
            "current": None,
            "last_bbox": None,
            "last_seen": None,
            "emitted": False
        })

        current: Optional[Dict[str, Any]] = track["current"]
        score = face["score"]

        # Absorb ULP-scale jitter: caller derives `timestamp` as `offset + n/rate`
        # while `frame_period` is `1/rate`, and the two paths can diverge by up
        # to ~1e-13 for long offsets. `merge_gap` is measured in seconds, so a
        # microsecond tolerance can't blur any user-meaningful behavior.
        in_same_segment = current is not None and timestamp - current["end"] <= frame_period + merge_gap + 1e-6

        if in_same_segment and bounding_box_smoothing and track["last_bbox"] is not None:
            bounding_box = self._blend_bounding_box(track["last_bbox"], face["bounding_box"], bounding_box_smoothing)
            track["last_bbox"] = bounding_box
            face = { **face, "bounding_box": tuple(int(round(value)) for value in bounding_box) }
        else:
            track["last_bbox"] = tuple(float(value) for value in face["bounding_box"])

        track["last_seen"] = timestamp

        if extract_image_source is not None:
            image_source, origin = extract_image_source(face["bounding_box"])

            if image_source is not None:
                face = { **face, "image_source": image_source, "image_source_origin": origin }

        # `face_with_image` aliases the current face while it still carries
        # the padded sub-crop reference, so `best_face` can crop the
        # representative image later; the per-frame `face` is then rebound to
        # a sub-dict without `image_source` unless the caller asked for
        # per-detection crops, so non-streaming runs don't pin a padded BGR
        # sub-crop per detected face in `tracked_frames`.
        face_with_image = face

        if "image_source" in face and not stash_image_source:
            face = { key: value for key, value in face.items() if key not in ("image_source", "image_source_origin") }

        if in_same_segment:
            current["end"] = timestamp
            current["frame_count"] += 1

            if score > current["best_face"]["score"]:
                current["best_face"] = self._build_face_with_image(face_with_image, crop_margin_ratio)

            tracked_segment = None
        else:
            tracked_segment = current

            if tracked_segment is not None:
                track["segments"].append(tracked_segment)

            track["current"] = {
                "start":       timestamp,
                "end":         timestamp,
                "frame_count": 1,
                "best_face":   self._build_face_with_image(face_with_image, crop_margin_ratio),
            }

            track["emitted"] = False

        return face, tracked_segment

    def _sweep_idle_tracks(
        self,
        cluster_tracks: Dict[int, Dict[str, Any]],
        centroids_state: Dict[str, Any],
        timestamp: float,
        frame_period: float,
        merge_gap: float,
        params: Dict[str, Any],
    ) -> List[Tuple[int, Optional[Dict[str, Any]], Dict[str, Any]]]:
        """Sweep clusters that have gone idle past `merge_gap` at `timestamp`.

        For each such cluster, seal any still-open `current` segment (returning
        a segment chunk to emit) and produce a track chunk with the running
        aggregates. Mutates track state: seals `current` into `segments`, sets
        `emitted=True` so the same idle stretch is not announced twice. A later
        detection on the same cluster resets `emitted` in `_add_face_to_track`,
        so re-emission on the next idle period is intentional."""
        chunks: List[Tuple[int, Optional[Dict[str, Any]], Dict[str, Any]]] = []
        min_frame_count = params["min_frame_count"]

        for cluster_id in sorted(cluster_tracks.keys()):
            track = cluster_tracks[cluster_id]
            last_seen = track.get("last_seen")

            if last_seen is None:
                continue

            if timestamp - last_seen <= frame_period + merge_gap + 1e-6:
                continue

            if track["current"] is None and track["emitted"]:
                continue

            segment_chunk: Optional[Dict[str, Any]] = None
            current = track["current"]

            if current is not None:
                track["segments"].append(current)
                track["current"] = None
                segment_chunk = self._build_segment_chunk(cluster_id, current, params)

            track_frame_count = sum(segment["frame_count"] for segment in track["segments"])

            if track_frame_count < min_frame_count:
                continue

            chunks.append((
                cluster_id,
                segment_chunk,
                self._build_track_chunk(cluster_id, track, centroids_state, params),
            ))

            track["emitted"] = True

        return chunks

    def _flush_remaining_tracks(
        self,
        cluster_tracks: Dict[int, Dict[str, Any]],
        centroids_state: Dict[str, Any],
        params: Dict[str, Any],
    ) -> List[Tuple[int, Optional[Dict[str, Any]], Dict[str, Any]]]:
        """Emit a track chunk (and any still-open segment) for every cluster
        that hasn't been announced yet. Called once when the frame stream
        ends: at that point every remaining cluster is authoritative, so we
        skip the idle-timeout check and treat `emitted=True` as the only
        reason to omit a cluster."""
        chunks: List[Tuple[int, Optional[Dict[str, Any]], Dict[str, Any]]] = []
        min_frame_count = params["min_frame_count"]

        for cluster_id in sorted(cluster_tracks.keys()):
            track = cluster_tracks[cluster_id]

            if track["current"] is None and track["emitted"]:
                continue

            segment_chunk: Optional[Dict[str, Any]] = None
            current = track["current"]

            if current is not None:
                track["segments"].append(current)
                track["current"] = None
                segment_chunk = self._build_segment_chunk(cluster_id, current, params)

            track_frame_count = sum(segment["frame_count"] for segment in track["segments"])

            if track_frame_count < min_frame_count:
                continue

            chunks.append((
                cluster_id,
                segment_chunk,
                self._build_track_chunk(cluster_id, track, centroids_state, params),
            ))

            track["emitted"] = True

        return chunks

    def _interpolate_missing_faces(
        self,
        tracked_frames: List[Dict[str, Any]],
        merge_gap: float,
        max_track_distance: float,
    ) -> None:
        """Walk every frame in chronological order, and for each cluster,
        interpolate bounding boxes between consecutive detections whose gap is
        within `merge_gap` + the current frame's prior interval. The threshold
        and the `max_track_distance` allowance both ride the per-frame interval
        so this mirrors the streaming path's `in_same_segment` verdict —
        including VFR inputs where no fixed `frame_rate` captures the real
        cadence. Interpolated faces are merged into each frame's
        `tracked_faces` in place; `interpolated_faces` is stripped so
        downstream code sees a single unified list."""
        # Track each cluster's most recent detection's frame index too so we
        # can hand the interpolator a bounded [start, end) range instead of
        # re-scanning every frame per anchor pair — otherwise the cost is
        # O(anchor_pairs × total_frames) on long videos.
        last_face_by_cluster: Dict[int, Tuple[int, float, Dict[str, Any]]] = {}

        for frame in tracked_frames:
            frame.setdefault("interpolated_faces", [])

        for current_index, frame in enumerate(tracked_frames):
            timestamp = frame["timestamp"]
            frame_period = timestamp - tracked_frames[current_index - 1]["timestamp"] if current_index > 0 else 0.0
            threshold = merge_gap + frame_period + 1e-6

            for face, cluster_id in frame["tracked_faces"]:
                last_face = last_face_by_cluster.get(cluster_id)

                if last_face is not None:
                    prev_index, prev_timestamp, prev_face = last_face

                    if timestamp - prev_timestamp <= threshold:
                        self._interpolate_between_faces(
                            tracked_frames,
                            prev_index + 1,
                            current_index,
                            cluster_id,
                            prev_timestamp,
                            prev_face,
                            timestamp,
                            face,
                            frame_period,
                            max_track_distance,
                        )
                last_face_by_cluster[cluster_id] = (current_index, timestamp, face)

        for frame in tracked_frames:
            frame["tracked_faces"] = frame["tracked_faces"] + frame["interpolated_faces"]
            del frame["interpolated_faces"]

    def _interpolate_between_faces(
        self,
        frames: List[Dict[str, Any]],
        start_index: int,
        end_index: int,
        cluster_id: int,
        prev_timestamp: float,
        prev_face: Dict[str, Any],
        current_timestamp: float,
        current_face: Dict[str, Any],
        frame_period: float,
        max_track_distance: float,
    ) -> None:
        """Fill in a cluster's missing detections between two anchors by linear
        bounding-box interpolation. Frames whose timestamp lies strictly between
        `prev_timestamp` and `current_timestamp` and that have no detection (real or interpolated)
        for `cluster_id` receive a synthetic face. The interpolated bboxes are
        appended to `interpolated_faces` so callers can distinguish them from real
        detections and merge later.

        Anchors that jump farther than `max_track_distance * face_size` per
        frame are treated as an implausible trajectory (fast pan, cut, tracker
        id reuse) and skipped so downstream doesn't see a ghost sliding across
        the frame. The allowance scales with the number of frames in the gap
        so a normal moving subject over a few missed frames still qualifies."""
        span = current_timestamp - prev_timestamp

        if span <= 0:
            return

        current_bbox = current_face["bounding_box"]
        prev_bbox = prev_face["bounding_box"]

        if max_track_distance > 0.0:
            gap_frames = max(1, int(round(span / frame_period)))
            face_size = max(current_bbox[2] - current_bbox[0], current_bbox[3] - current_bbox[1])

            if self._bounding_box_center_distance(prev_bbox, current_bbox) > max_track_distance * face_size * gap_frames:
                return

        for index in range(start_index, end_index):
            frame = frames[index]
            frame_timestamp = frame["timestamp"]

            if frame_timestamp <= prev_timestamp or frame_timestamp >= current_timestamp:
                continue

            if any(cid == cluster_id for _, cid in frame["tracked_faces"]):
                continue

            if any(cid == cluster_id for _, cid in frame["interpolated_faces"]):
                continue

            ratio = (frame_timestamp - prev_timestamp) / span
            interpolated_bbox = (
                int(round(prev_bbox[0] + (current_bbox[0] - prev_bbox[0]) * ratio)),
                int(round(prev_bbox[1] + (current_bbox[1] - prev_bbox[1]) * ratio)),
                int(round(prev_bbox[2] + (current_bbox[2] - prev_bbox[2]) * ratio)),
                int(round(prev_bbox[3] + (current_bbox[3] - prev_bbox[3]) * ratio)),
            )
            frame["interpolated_faces"].append(({ **prev_face, "bounding_box": interpolated_bbox, "interpolated": True }, cluster_id))

    def _image_source_extractor(self, image_cv: np.ndarray, params: Dict[str, Any]) -> ExtractImageSourceCallable:
        """Bind the current frame and padding into an image_source extractor.

        Valid only while the originating `_track_frame` call runs; never store
        the returned callable on track state, or the frame buffer outlives it.
        """
        return partial(self._extract_face_region, image_cv, crop_margin_ratio=params["crop_margin_ratio"])

    def _build_detected_faces(self, detections: List[Face], return_gender_age: bool) -> List[Dict[str, Any]]:
        # image_source stashing happens later in `_add_face_to_track`, once the
        # final (post-smoothing) bbox is known, so the stashed sub-crop can be
        # sized exactly to `crop_margin_ratio` instead of guessing a margin
        # that compensates for both padding and smoothing drift. We deliberately
        # never stash the full frame — a long track keeps every referenced face
        # alive via `tracked_frames`, `last_face_by_cluster`, and interpolation
        # copies, so a full-frame reference balloons into gigabytes on hour-long
        # inputs.
        faces: List[Dict[str, Any]] = []

        for detection in detections:
            embedding = getattr(detection, "normed_embedding", None)

            if embedding is None:
                continue

            x1, y1, x2, y2 = detection.bbox
            bounding_box = (int(x1), int(y1), int(x2), int(y2))

            face: Dict[str, Any] = {
                "embedding":    embedding,
                "bounding_box": bounding_box,
                "score":        float(getattr(detection, "det_score", 0.0)),
            }

            if return_gender_age:
                gender = getattr(detection, "gender", None)
                age = getattr(detection, "age", None)

                if gender is not None:
                    face["gender"] = int(gender)

                if age is not None:
                    face["age"] = int(age)

            faces.append(face)

        return faces

    def _build_face_with_image(self, face: Dict[str, Any], crop_margin_ratio: float) -> Dict[str, Any]:
        """Copy `face` and swap its `image_source` (BGR sub-crop around the
        detection) for a cropped PIL `image`. Called only when a face is picked
        as a segment's best, so the PIL conversion cost is paid once per
        segment instead of per frame."""
        face_with_image: Dict[str, Any] = {
            key: value for key, value in face.items() if key not in ("image_source", "image_source_origin")
        }
        image_source = face.get("image_source")

        if image_source is not None:
            face_with_image["image"] = self._crop_face_image(
                image_source,
                face["bounding_box"],
                crop_margin_ratio,
                origin=face.get("image_source_origin", (0, 0)),
            )

        return face_with_image

    @staticmethod
    def _crop_face_image(
        image_cv: np.ndarray,
        bounding_box: Tuple[int, int, int, int],
        padding: float,
        origin: Tuple[int, int] = (0, 0),
    ) -> Optional[PILImage.Image]:
        """Crop the face at its detected bounding box (as `(x1, y1, x2, y2)`
        in the original frame's coordinate system) at the frame's native
        resolution. `padding` grows the box by that ratio of its own
        width/height on each side before clipping to `image_cv`; embeddings
        still use the un-padded box, so this only affects the returned image.
        `origin` lets callers pass a pre-cropped sub-region of the frame:
        the bounding box is translated into `image_cv`-local coordinates
        before clipping, so a sub-crop with its top-left offset yields the
        same pixels as the full frame with `origin=(0, 0)` as long as the
        padded box stays inside the sub-crop.
        Returns None if the bounding box has no valid overlap with `image_cv`
        (fully outside the sub-crop or zero-area)."""
        import cv2

        height, width = image_cv.shape[:2]
        ox, oy = origin
        x1, y1, x2, y2 = bounding_box
        x1 -= ox
        y1 -= oy
        x2 -= ox
        y2 -= oy

        if padding > 0.0:
            w = x2 - x1
            h = y2 - y1
            x1 -= int(w * padding)
            y1 -= int(h * padding)
            x2 += int(w * padding)
            y2 += int(h * padding)

        cx1 = max(0, x1)
        cy1 = max(0, y1)
        cx2 = min(width, x2)
        cy2 = min(height, y2)

        if cx2 <= cx1 or cy2 <= cy1:
            return None

        face_crop = image_cv[cy1:cy2, cx1:cx2]

        return PILImage.fromarray(cv2.cvtColor(face_crop, cv2.COLOR_BGR2RGB))

    def _build_tracking_result(
        self,
        cluster_tracks: Dict[int, Dict[str, Any]],
        centroids_state: Dict[str, Any],
        frame_count: int,
        tracked_frames: List[Dict[str, Any]],
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        result: Dict[str, Any] = {}

        if params["return_tracks"]:
            min_frame_count = params["min_frame_count"]
            centroids: List[np.ndarray] = centroids_state["centroids"]
            tracks: List[Dict[str, Any]] = []

            for cluster_id in sorted(cluster_tracks.keys()):
                tracked_segments = cluster_tracks[cluster_id]["segments"]
                track_frame_count = sum(segment["frame_count"] for segment in tracked_segments)

                if track_frame_count < min_frame_count:
                    continue

                segments: List[Dict[str, Any]] = []

                for tracked_segment in tracked_segments:
                    best_face = tracked_segment["best_face"]
                    segment = {
                        "start_time": format_timecode(tracked_segment["start"]),
                        "end_time":   format_timecode(tracked_segment["end"]),
                        "duration":   format_timecode(tracked_segment["end"] - tracked_segment["start"]),
                        "score":      best_face["score"],
                    }

                    if params["return_track_image"] and "image" in best_face:
                        segment["image"] = best_face["image"]

                    segments.append(segment)

                best_segment = max(tracked_segments, key=lambda s: s["best_face"]["score"])
                best_face = best_segment["best_face"]

                track: Dict[str, Any] = {
                    "track_id":    cluster_id + 1,
                    "segments":    segments,
                    "frame_count": track_frame_count,
                    "score":       best_face["score"],
                }

                if params["return_embedding"]:
                    track["embedding"] = FaceEmbedding(centroids[cluster_id].tolist())

                if params["return_gender_age"]:
                    if "gender" in best_face:
                        track["gender"] = self._gender_to_label(best_face["gender"])

                    if "age" in best_face:
                        track["age"] = best_face["age"]

                tracks.append(track)

            result["tracks"] = tracks

        if params["return_detections"]:
            result["detections"] = [ self._serialize_tracked_frame(tracked_frame, params) for tracked_frame in tracked_frames ]

        if params["return_metadata"]:
            result["frame_count"] = frame_count

        return result

    def _build_track_chunk(
        self,
        cluster_id: int,
        track: Dict[str, Any],
        centroids_state: Dict[str, Any],
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        best_segment = max(track["segments"], key=lambda s: s["best_face"]["score"])
        best_face = best_segment["best_face"]

        chunk: Dict[str, Any] = {
            "type":          "track",
            "track_id":      cluster_id + 1,
            "segment_count": len(track["segments"]),
            "frame_count":   sum(segment["frame_count"] for segment in track["segments"]),
            "score":         best_face["score"],
        }

        if params["return_embedding"]:
            chunk["embedding"] = FaceEmbedding(centroids_state["centroids"][cluster_id].tolist())

        if params["return_gender_age"]:
            if "gender" in best_face:
                chunk["gender"] = self._gender_to_label(best_face["gender"])

            if "age" in best_face:
                chunk["age"] = best_face["age"]

        return chunk

    def _build_segment_chunk(
        self,
        cluster_id: int,
        tracked_segment: Dict[str, Any],
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        best_face = tracked_segment["best_face"]
        chunk: Dict[str, Any] = {
            "type":        "segment",
            "track_id":    cluster_id + 1,
            "start_time":  format_timecode(tracked_segment["start"]),
            "end_time":    format_timecode(tracked_segment["end"]),
            "duration":    format_timecode(tracked_segment["end"] - tracked_segment["start"]),
            "frame_count": tracked_segment["frame_count"],
            "score":       best_face["score"],
        }

        if params["return_track_image"] and "image" in best_face:
            chunk["image"] = best_face["image"]

        if params["return_gender_age"]:
            if "gender" in best_face:
                chunk["gender"] = self._gender_to_label(best_face["gender"])

            if "age" in best_face:
                chunk["age"] = best_face["age"]

        return chunk

    def _build_detection_chunk(self, tracked_frame: Dict[str, Any], params: Dict[str, Any]) -> Dict[str, Any]:
        chunk: Dict[str, Any] = {
            "type":      "detection",
            "number":    tracked_frame["number"],
            "timestamp": format_timecode(tracked_frame["timestamp"]),
            "faces":     [ self._serialize_tracked_face(tracked_face, cluster_id, params) for tracked_face, cluster_id in tracked_frame["tracked_faces"] ],
        }

        if params["return_frame_image"] and "image" in tracked_frame:
            chunk["image"] = tracked_frame["image"]

        return chunk

    def _serialize_tracked_frame(self, tracked_frame: Dict[str, Any], params: Dict[str, Any]) -> Dict[str, Any]:
        frame: Dict[str, Any] = {
            "number":    tracked_frame["number"],
            "timestamp": format_timecode(tracked_frame["timestamp"]),
            "faces":     [ self._serialize_tracked_face(tracked_face, cluster_id, params) for tracked_face, cluster_id in tracked_frame["tracked_faces"] ],
        }

        if params["return_frame_image"] and "image" in tracked_frame:
            frame["image"] = tracked_frame["image"]

        return frame

    def _serialize_tracked_face(self, tracked_face: Dict[str, Any], cluster_id: int, params: Dict[str, Any]) -> Dict[str, Any]:
        face: Dict[str, Any] = {
            "track_id":     cluster_id + 1,
            "bounding_box": self._serialize_bounding_box(tracked_face["bounding_box"]),
            "score":        tracked_face["score"],
        }

        if params["return_detection_image"]:
            image_source = tracked_face.get("image_source")

            if image_source is not None and not tracked_face.get("interpolated"):
                face["image"] = self._crop_face_image(
                    image_source,
                    tracked_face["bounding_box"],
                    params["crop_margin_ratio"],
                    origin=tracked_face.get("image_source_origin", (0, 0)),
                )
            else:
                face["image"] = None

        if params["return_gender_age"]:
            if "gender" in tracked_face:
                face["gender"] = self._gender_to_label(tracked_face["gender"])

            if "age" in tracked_face:
                face["age"] = tracked_face["age"]

        if tracked_face.get("interpolated"):
            face["interpolated"] = True

        return face

    @staticmethod
    def _serialize_bounding_box(bounding_box: Tuple[int, int, int, int]) -> Dict[str, int]:
        x1, y1, x2, y2 = bounding_box

        return { "x": x1, "y": y1, "width": x2 - x1, "height": y2 - y1 }

    @staticmethod
    def _blend_bounding_box(
        prev_bounding_box: Tuple[float, float, float, float],
        new_bounding_box: Tuple[float, float, float, float],
        smoothing: float,
    ) -> Tuple[float, float, float, float]:
        """EMA-blend `new_bounding_box` toward `prev_bounding_box` as floats.

        `smoothing` is the weight given to the previous frame's box, so a
        larger value produces a heavier tail and a slower response to
        movement (0 disables, 1 freezes on `prev_bounding_box`).
        """
        return tuple(smoothing * prev_bounding_box[n] + (1.0 - smoothing) * new_bounding_box[n] for n in range(4))

    @staticmethod
    def _bounding_box_center_distance(a: Tuple[int, int, int, int], b: Tuple[int, int, int, int]) -> float:
        """Euclidean distance between the centers of two bounding boxes."""
        ax = (a[0] + a[2]) / 2.0
        ay = (a[1] + a[3]) / 2.0
        bx = (b[0] + b[2]) / 2.0
        by = (b[1] + b[3]) / 2.0

        return ((ax - bx) ** 2 + (ay - by) ** 2) ** 0.5

    @staticmethod
    def _bounding_box_overlap(a: Tuple[int, int, int, int], b: Tuple[int, int, int, int]) -> float:
        """Ratio of shared area to combined area of two bounding boxes. Returns 1.0
        for identical boxes and 0.0 for boxes that do not touch."""
        ax1, ay1, ax2, ay2 = a
        bx1, by1, bx2, by2 = b

        ix1, iy1 = max(ax1, bx1), max(ay1, by1)
        ix2, iy2 = min(ax2, bx2), min(ay2, by2)

        if ix2 <= ix1 or iy2 <= iy1:
            return 0.0

        intersection = (ix2 - ix1) * (iy2 - iy1)
        union = (ax2 - ax1) * (ay2 - ay1) + (bx2 - bx1) * (by2 - by1) - intersection

        return intersection / union if union > 0 else 0.0

    @staticmethod
    def _bounding_box_meets_min_size(bounding_box: Tuple[int, int, int, int], min_size: int) -> bool:
        """Whether both sides of `bounding_box` are at least `min_size` pixels."""
        x1, y1, x2, y2 = bounding_box

        return min(x2 - x1, y2 - y1) >= min_size

    @staticmethod
    def _gender_to_label(gender: int) -> str:
        return "male" if gender == 1 else "female"

    @classmethod
    def _extract_face_region(
        cls,
        image_cv: np.ndarray,
        bounding_box: Tuple[int, int, int, int],
        crop_margin_ratio: float = 0.0,
    ) -> Tuple[Optional[np.ndarray], Tuple[int, int]]:
        """Copy the region of `image_cv` around `bounding_box` grown by
        `crop_margin_ratio` on each side, returning `(sub_crop, (ox, oy))`.
        Callers invoke this after smoothing is applied so the sub-crop is sized
        to exactly match `_crop_face_image(padding=...)`; margin and crop share
        the same `int(w * padding)` / `int(h * padding)` truncation, so pixels
        line up at the boundary with no "pixel-identical only on paper" caveat.
        The copy — not a view — is what lets the caller drop the original
        frame while retaining just the face's neighborhood; a numpy slice
        keeps the parent buffer alive and defeats the point of this fix.
        Returns `(None, (0, 0))` if the padded box has no valid overlap with
        the frame."""
        height, width = image_cv.shape[:2]
        x1, y1, x2, y2 = bounding_box
        margin = max(0.0, crop_margin_ratio)

        mx1 = max(0, x1 - int((x2 - x1) * margin))
        my1 = max(0, y1 - int((y2 - y1) * margin))
        mx2 = min(width, x2 + int((x2 - x1) * margin))
        my2 = min(height, y2 + int((y2 - y1) * margin))

        if mx2 <= mx1 or my2 <= my1:
            return None, (0, 0)

        return image_cv[my1:my2, mx1:mx2].copy(), (mx1, my1)

class InsightfaceFaceTrackingTaskDriver(ModelTaskDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.model: Optional[FaceAnalysis] = None
        self.ctx_id: int = -1

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [
            *(super()._get_setup_requirements() or []),
            ("onnxruntime", get_onnxruntime_distributions()),
            "insightface",
            "opencv-python",
        ]

    async def _load_model(self) -> None:
        self.model, self.ctx_id = await self._load_pretrained_model()

    async def _unload_model(self) -> None:
        self.model = None
        self.ctx_id = -1

    async def _load_pretrained_model(self) -> Tuple[FaceAnalysis, int]:
        from insightface.app import FaceAnalysis

        root, name = await self._provision_model(self.config.model, prefetch=True)
        device = self._resolve_device(self.config.device, use_torch=False)
        ctx_id = device.index or 0 if device.type == "cuda" else -1

        def _load() -> FaceAnalysis:
            providers = resolve_onnx_providers(device)
            allowed_modules = [ module.value for module in self.config.allowed_modules ] if self.config.allowed_modules else None

            logging.debug(f"InsightFace providers: {providers}, allowed_modules: {allowed_modules}")

            model = FaceAnalysis(name=name, root=root, providers=providers, allowed_modules=allowed_modules)
            model.prepare(ctx_id=ctx_id)

            return model

        model = await self._run_in_executor(_load)

        return model, ctx_id

    async def _provision_model(self, model: ModelConfig, prefetch: bool = False) -> Tuple[str, str]:
        path = await super()._provision_model(model, prefetch=prefetch)

        # `FaceAnalysis(name=X, root=R)` expects the pack at `R/models/X/*.onnx`.
        # Reconcile whatever the generic provisioner produced with that layout:
        #   1. Flatten `path/name/` archive nesting if present.
        #   2. Ensure a `models` directory (or symlink) sits alongside the pack.
        name = os.path.basename(path)
        self._flatten_nested_pack(path, name)

        root = os.path.dirname(path)
        self._ensure_models_dir(root)

        # If the pack already lives under a real `models/` directory (e.g. the
        # user pointed `path` at `.../models/antelopev2`), step one level up so
        # `root` names the parent, not the `models` dir itself.
        if os.path.basename(root) == "models" and not os.path.islink(root):
            root = os.path.dirname(root)

        return (root, name)

    @staticmethod
    def _flatten_nested_pack(path: str, name: str) -> None:
        """Some InsightFace archives (e.g. antelopev2.zip) wrap the model files
        in a top-level directory that matches the pack name, so extraction into
        `path/` yields `path/name/*.onnx` instead of `path/*.onnx`. Move the
        files up one level so the layout matches what `FaceAnalysis` expects."""
        nested = os.path.join(path, name)

        if not os.path.isdir(nested):
            return

        for entry in os.listdir(nested):
            src = os.path.join(nested, entry)
            dst = os.path.join(path, entry)

            if os.path.exists(dst):
                continue

            shutil.move(src, dst)

        if not os.listdir(nested):
            os.rmdir(nested)

    @staticmethod
    def _ensure_models_dir(root: str) -> None:
        """`FaceAnalysis` resolves models under `root/models/`. If the caller's
        `root` doesn't already end in `models`, plant a symlink so both layouts
        work. Recreate the link if it's dangling or points somewhere unexpected
        so re-runs after a failed provisioning don't get stuck."""
        if os.path.basename(root) == "models":
            return

        link_path = os.path.join(root, "models")
        target = os.path.abspath(root)

        if os.path.islink(link_path):
            if os.path.realpath(link_path) == target:
                return

            os.unlink(link_path)
        elif os.path.exists(link_path):
            return

        os.symlink(target, link_path, target_is_directory=True)

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await InsightfaceFaceTrackingTaskAction(
            self.owner,
            action,
            self,
            self.model,
            self.ctx_id
        ).run(context)
