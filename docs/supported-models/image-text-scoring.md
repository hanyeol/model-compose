# image-text-scoring

Score how well an image matches a caption, or rank many captions against one image (zero-shot classification / CLIPScore / caption re-ranking). The task reuses the same dual-encoder backbones as image-embedding but exposes a `score` / `rank` action that returns cosine similarity plus optional softmax.

### CLIP

OpenAI's contrastive image-text transformer. Produces an uncalibrated cosine similarity between image and text embeddings — great for in-batch ranking (zero-shot classification, caption selection) but absolute scores are hard to threshold. The canonical choice for CLIPScore.

- **Checkpoints**: `openai/clip-vit-base-patch32`, `openai/clip-vit-large-patch14`
- **Format / Driver**: `safetensors` / `huggingface` (`clip`)
- **Devices**: CPU / CUDA (RTX 4090 class).
- **Runtime**: `native`
- **Demands (estimated)**: `cpu`/`cuda: ~0.5GB` (base/32) to `~2GB` (ViT-L/14) in bf16.
- **License**: mit / apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-text-scoring
    driver: huggingface
    architecture: clip
    model: openai/clip-vit-base-patch32
    device: cuda
    max_concurrent_count: 1
    actions:
      - id: score
        image: ${input.image as image}
        text: ${input.text as text}
        output: ${result}
      - id: rank
        image: ${input.image as image[]}
        text: ${input.text as text[]}
        params:
          return_softmax: true
        output: ${result}
  ```

### SigLIP

Sigmoid-loss variant of CLIP. Because it's trained with a per-pair sigmoid instead of an in-batch softmax, absolute scores are better calibrated — a single image/text pair's score is meaningful on its own, not just relative to a batch. Pick SigLIP over CLIP when you want a thresholdable score, or when so400m's accuracy/cost trade-off is attractive.

- **Checkpoints**: `google/siglip-base-patch16-256`, `google/siglip-so400m-patch14-384`
- **Format / Driver**: `safetensors` / `huggingface` (`siglip`)
- **Devices**: CUDA (RTX 4090 class).
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: ~0.8GB` (base) to `~2GB` (so400m) in bf16.
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-text-scoring
    driver: huggingface
    architecture: siglip
    model: google/siglip-base-patch16-256
    device: cuda
    max_concurrent_count: 1
    actions:
      - id: score
        image: ${input.image as image}
        text: ${input.text as text}
        output: ${result}
      - id: rank
        image: ${input.image as image[]}
        text: ${input.text as text[]}
        params:
          return_softmax: true
        output: ${result}
  ```
