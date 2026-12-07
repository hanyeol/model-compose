# Image Captioning Example (GIT)

This example captions images using Microsoft's GIT (Generative Image-to-text Transformer), exposed through model-compose's built-in image-to-text task.

## Prerequisites

- model-compose installed and available in your PATH
- Sufficient resources to run GIT-base (recommended: 4GB+ RAM, GPU optional)
- Internet connection for the initial model download (~700 MB)

## How to Run

1. Start the service:
   ```bash
   model-compose up
   ```

2. Run the workflow:

   **Using API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/image.jpg"
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload an image
   - Click "Run Workflow"

   **Using CLI:**
   ```bash
   model-compose run --input '{"image": "/path/to/image.jpg"}'
   ```

## Component Details

- **Model**: [microsoft/git-base-coco](https://huggingface.co/microsoft/git-base-coco)
- **Architecture**: `git` (Generative Image-to-text Transformer; CLIP-style image encoder + GPT-style text decoder)
- **Parameters**: ~170M
- **Fine-tuning**: MS COCO captions
- **License**: MIT

### Input Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `image` | image | Yes | Input image file (JPEG, PNG, etc.) |
| `prompt` | text | No | Optional short prompt; GIT can perform simple VQA when a question is provided |

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `generated` | text | Caption (or short answer) produced by GIT |

## Tips

- **Caption style**: Trained on COCO, GIT produces short, descriptive captions (`"a dog running on a beach"`). For long or stylized descriptions, pick BLIP-2 or a vision-language chat model instead.
- **Larger variant**: Swap `microsoft/git-base-coco` for `microsoft/git-large-coco` (~700M parameters) or `microsoft/git-large-textcaps` for text-heavy images (signs, screenshots).
- **VQA mode**: Supply a short `prompt` (e.g. `"what color is the car"`) — GIT was also fine-tuned on VQAv2 variants (`microsoft/git-base-vqav2`).
- **Resolution**: GIT uses a fixed CLIP-style image input (224x224); very detailed scenes may lose fine information.

## Troubleshooting

- **Overly generic captions**: Try the `git-large-coco` checkpoint, or add a prompt for guided generation.
- **Slow first request**: Initial weight download (~700 MB) and load take under a minute on typical hardware; subsequent runs reuse the cache.
- **Noisy outputs on text-heavy images**: Use the `microsoft/git-large-textcaps` variant, which was tuned to read text inside images.
