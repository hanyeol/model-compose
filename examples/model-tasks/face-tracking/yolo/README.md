# Face Tracking Model Task Example (YOLO)

This example tracks faces across a video's frames using an Ultralytics YOLO face detector paired with ByteTrack / BoT-SORT via model-compose's built-in `face-tracking` task. Frames are sampled from an uploaded video at a fixed interval, run through detection, and associated across frames by the Ultralytics tracker so that each on-screen face receives a persistent track ID — yielding a per-person segment report with timecoded segments.

## Overview

This workflow provides a lightweight face tracker that:

1. **YOLO Face Detector**: Runs `face_yolov8n.pt` from the adetailer hub locally — a compact ~6 MB detector trained for faces
2. **Frame Sampling**: Extracts frames from the input video at a user-controlled interval with ffmpeg
3. **Ultralytics Tracker**: Hands detections to ByteTrack (default) or BoT-SORT to maintain track IDs across frames by position/motion
4. **Segments**: Aggregates per-frame timestamps into merged `start_time / end_time / duration` segments per track
5. **Automatic Model Management**: Fetches the YOLO weights from HuggingFace on first run and caches them locally for reuse

Unlike the InsightFace variant, YOLO face returns bounding boxes only — there are no identity embeddings, so this task uses spatial association rather than cosine clustering, and will not re-identify the same person across shot cuts or long absences.

## Preparation

### Prerequisites

- model-compose installed and available in your PATH
- ffmpeg installed and available in your PATH (for frame extraction)
- Sufficient system resources to run YOLO (recommended: 4GB+ RAM)
- Python environment with `ultralytics` and `torch` (installed automatically on first run)

### Model Setup

The default `face_yolov8n.pt` checkpoint is downloaded automatically on first run from the adetailer HuggingFace repo and cached under `~/.cache/mindor/models/ultralytics/`. To use a pre-downloaded copy, uncomment the full `model:` block in `model-compose.yml` and point `path` at a local `.pt` file.

### Environment Configuration

Navigate to this example directory:

```bash
cd examples/model-tasks/face-tracking/yolo
```

No further configuration is required — the model is fetched on first run.

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```

2. **Run the workflow:**

   **Using API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "clip=@/path/to/video.mp4" \
     -F 'input={"video": "@clip", "frame_interval": 15, "sampled_frame_rate": 2.0}'
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload a `video` file
   - Adjust `frame_interval` / `sampled_frame_rate` / `min_confidence` / `tracker` if desired
   - Click the "Run Workflow" button

   **Using CLI:**
   ```bash
   model-compose run --input '{"video": "/path/to/video.mp4", "frame_interval": 15, "sampled_frame_rate": 2.0}'
   ```

## Component Details

### Frame Extractor Component
- **Type**: `video-frame-extractor`
- **Driver**: `ffmpeg`
- **Purpose**: Sample frames at a fixed cadence and stream them to the tracker as bare images
- **Streaming**: On. The extractor's per-chunk shape is projected down to the `image` so downstream consumers see a bare image stream and long videos never buffer whole.

### Face Tracking Model Component
- **Type**: Model component with `face-tracking` task
- **Family**: `yolo` (custom driver, Ultralytics-based)
- **Model**: `Bingsu/adetailer/face_yolov8n.pt` (auto-downloaded on first run)
- **Tracker**: `bytetrack` (default) or `botsort` — selects the Ultralytics association algorithm
- **Features**:
  - Detects faces per frame and assigns a persistent track ID by spatial/motion association
  - Emits per-track segments (`start_time` / `end_time` / `duration`) in H:MM:SS.mmm timecode form
  - No identity embedding — runs with `return_embedding: false` only (set by the schema)
  - Serial execution (`max_concurrent_count: 1`) to keep GPU memory bounded

### Model Information: YOLOv8-n Face
- **Author**: Bingsu / adetailer
- **Backbone**: YOLOv8-n (~3.2M parameters)
- **Output**: Face bounding boxes with confidence (no landmarks, no gender/age)
- **Weights hub**: [Bingsu/adetailer](https://huggingface.co/Bingsu/adetailer)
- **License**: Checkpoint reuses Ultralytics YOLOv8 weights (AGPL-3.0). Use `face_yolov8*.pt` under the AGPL for research and open-source projects; for commercial use obtain an Ultralytics license.

## Workflow Details

### Input Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `video` | video (file) | Yes | - | Input video file |
| `frame_interval` | number | No | 15 | Sample every Nth frame at extraction time |
| `sampled_frame_rate` | number | No | 2.0 | Frames-per-second of the *sampled* sequence, used to derive per-frame timestamps. Set to `source_fps / frame_interval` |
| `min_confidence` | number | No | 0.5 | Minimum detection confidence a face must reach (0–1) |
| `detection_size` | number | No | 640 | Detector input resolution in pixels; longer image side is resized to this length |
| `iou_threshold` | number | No | 0.45 | IoU threshold used by non-maximum suppression |
| `tracker` | string | No | `bytetrack` | Ultralytics tracker — `bytetrack` or `botsort` |
| `min_frame_count` | number | No | 2 | Discard tracks that appear in fewer than this many sampled frames |
| `merge_gap` | number | No | 0.5 | Merge adjacent segments separated by less than this many seconds |
| `return_track_image` | boolean | No | true | Attach one face crop per segment, taken at the detected box |
| `return_detection_image` | boolean | No | false | Attach a face crop to every per-frame detection entry |
| `crop_margin_ratio` | number | No | 0.2 | Grow each returned crop's bounding box by this fraction on each side |

### Output Format

`report` is a JSON object with `tracks` (one entry per detected identity, with its segments) and `frame_count` (total sampled frames). Each segment carries `start_time`, `end_time`, `duration`, and `score`, plus the representative face crop `image` when `return_track_image` is enabled.

## System Requirements

### Minimum Requirements
- **RAM**: 4GB (recommended 8GB+)
- **Disk Space**: ~10 MB for the YOLOv8-n face checkpoint
- **CPU**: Any modern x86_64 or ARM64 processor
- **Internet**: Required for the one-time model download

### Performance Notes
- YOLOv8-n is substantially faster than InsightFace's SCRFD on CPU
- GPU (CUDA / MPS) significantly improves throughput; half-precision (`precision: float16`) halves latency on CUDA
- First run initializes Ultralytics and downloads the checkpoint — subsequent runs are faster

## Customization

### Choosing a Larger Face Detector

Swap `face_yolov8n.pt` for `face_yolov8s.pt` or `face_yolov8m.pt` for better recall on small/distant faces at the cost of latency. Any Ultralytics `.pt` face checkpoint works.

### ByteTrack vs BoT-SORT

- `bytetrack`: lighter and the Ultralytics default; purely motion/IoU-based
- `botsort`: adds a ReID-light appearance cue — helps across brief occlusions and close crossings, at some CPU cost

Switch at runtime with `--input '{"tracker": "botsort"}'`.

## Troubleshooting

### Common Issues

1. **Missed small faces**: Raise `detection_size` (e.g. `960`), or switch to a larger checkpoint.
2. **Same person split into multiple tracks**: Raise `merge_gap` to bridge short gaps, or switch to `botsort` for better handling of brief occlusions.
3. **No tracks returned**: Lower `min_confidence` (e.g. `0.3`) or `min_frame_count`.
4. **`return_embedding` rejected**: YOLO face emits bounding boxes only. Pair this task with a separate `face-embedding` component if you need identity vectors.

### Performance Optimization

- **GPU**: Set `device: cuda:0` and `precision: float16` for the biggest latency win
- **Detection Size**: Lowering `detection_size` to 416/512 trades recall for speed
- **Sample Rate**: Halving the sampled fps roughly halves runtime

## Related Examples

- `face-tracking/insightface`: Identity-embedding tracker with cross-shot re-identification
- `face-embedding`: Extract a single identity embedding from a still image
- `face-swap`: Transfer a face identity from a source image to a target image
