# Object Detection Model Task Example (OWLv2)

This example demonstrates how to use Google's OWLv2 open-vocabulary detector to find objects in an image by free-text labels, without being limited to a fixed class list like COCO.

## Overview

This workflow provides open-vocabulary object detection that:

1. **Free-Text Labels**: Accepts any natural-language phrase (e.g. `"a red polo shirt"`, `"a Buddha statue"`) — not just a fixed class list.
2. **Bounding Boxes**: Returns per-object axis-aligned bounding boxes with the matching label and confidence score.
3. **HuggingFace Checkpoints**: Works with any `Owlv2ForObjectDetection` checkpoint on the Hub.
4. **Score + IoU Thresholds**: Filter detections by `min_confidence` and suppress overlaps via `iou_threshold`.
5. **Automatic Model Management**: Downloads and caches the model from the Hub on first use.

## Preparation

### Prerequisites

- model-compose installed and available in your PATH
- Sufficient system resources to run OWLv2 (recommended: GPU with ~1 GB VRAM for `base-ensemble`, or a modern CPU)
- Python environment with `transformers`, `torch`, and `torchvision` (installed automatically on first run)

### Why Open-Vocabulary Detection

Unlike YOLO, which is limited to the classes its weights were trained on, OWLv2 lets you describe the subject in natural language at inference time:

**Benefits of Open-Vocabulary Detection:**
- **Novel Classes**: Detects anything you can name — no retraining required.
- **Prompt-Driven Pipelines**: Great for cropping the subject named in a generation prompt before scoring, captioning, or masking.
- **One Model, Many Vocabularies**: Swap label sets per request without reloading the model.
- **Privacy & Cost**: All inference is local — no per-image API fees, no data leaving your machine.

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```

2. **Run the workflow:**

   **Using API:**
   ```bash
   # Detect a single free-text subject
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/image.jpg" \
     -F 'input={"image": "@image", "labels": ["a red polo shirt"]}'

   # Detect multiple labels with a looser score threshold
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/image.jpg" \
     -F 'input={"image": "@image", "labels": ["a dog", "a frisbee"], "min_confidence": 0.05}'
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload an image file
   - Enter one or more free-text labels, and optionally adjust `min_confidence`, `iou_threshold`, `max_detection_count`, `agnostic_nms`, and `crop_margin_ratio`
   - Click the "Run Workflow" button

## Result Format

```json
{
  "objects": [
    {
      "label": "a red polo shirt",
      "label_id": 0,
      "score": 0.42,
      "bounding_box": { "x": 320, "y": 180, "width": 220, "height": 460 }
    }
  ],
  "width": 1920,
  "height": 1080
}
```

- `label` — The original free-text query that matched this box.
- `label_id` — Index of that query in the submitted `labels` list.
- `score` — Detection confidence in `[0, 1]`.
- `bounding_box` — `{x, y, width, height}` in pixels, top-left origin.

## Using a Different Checkpoint

Swap the `model` in `model-compose.yml` for any OWLv2 or OWLViT checkpoint on the Hub. For the larger OWLv2 ensemble:

```yaml
component:
  type: model
  task: object-detection
  driver: huggingface
  architecture: owlv2
  model: google/owlv2-large-patch14-ensemble
  action:
    image: ${input.image as image}
    labels: ${input.labels as list}
```

Or the original OWL-ViT, with a smaller footprint:

```yaml
component:
  type: model
  task: object-detection
  driver: huggingface
  architecture: owlvit
  model: google/owlvit-base-patch32
  action:
    image: ${input.image as image}
    labels: ${input.labels as list}
```

## Action Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `image` | image | (required) | Input image |
| `labels` | list[str] | (required) | Free-text label queries — the detector only returns boxes matching these |
| `max_detection_count` | int | `300` | Maximum detections kept per image (applied after NMS) |
| `crop_margin_ratio` | float | `0.0` | Expand each bounding box by this ratio of its width/height on every side (e.g. `0.1` = 10%). Clamped to image bounds. Useful when feeding boxes to crop or SAM box prompts |
| `params.min_confidence` | float | `0.25` | Minimum detection confidence |
| `params.iou_threshold` | float | `0.7` | IoU threshold for non-maximum suppression |
| `params.agnostic_nms` | bool | `false` | Perform class-agnostic NMS across all labels |

> OWLv2 tends to produce lower absolute confidence scores than closed-vocabulary detectors like YOLO. Start with `min_confidence: 0.1` and `iou_threshold: 0.3` and tune from there.
