# image-embedding

Encode an image into a fixed-length vector for retrieval, clustering, nearest-neighbour lookup, or as a visual front-end to a multimodal index. Pick a dual-encoder (CLIP, SigLIP) when the vectors need to share a space with text; pick a self-supervised vision encoder (DINOv2) when only image-to-image similarity matters; pick a VLM-based embedder (Nemotron Embed VL) for richer compositional semantics at a higher compute cost.

### CLIP

OpenAI's contrastive image-text transformer with a ViT image tower and a jointly trained projection head. The default choice for image-text retrieval and the lowest-friction way to get a vector that lives in the same space as a text prompt.

- **Checkpoints**: `openai/clip-vit-base-patch32`, `openai/clip-vit-large-patch14`, `laion/CLIP-ViT-B-32-laion2B-s34B-b79K`, `laion/CLIP-ViT-H-14-laion2B-s32B-b79K`
- **Format / Driver**: `safetensors` / `huggingface` (`clip`)
- **Devices**: CPU / CUDA (RTX 4090 class). Large/H variants prefer CUDA.
- **Runtime**: `native`
- **Demands (estimated)**: `cpu`/`cuda: ~0.5GB` (base/32) to `~2GB` (ViT-L/14) to `~2.5GB` (ViT-H/14) in bf16.
- **License**: apache-2.0 / mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-embedding
    driver: huggingface
    architecture: clip
    model: openai/clip-vit-base-patch32
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      params:
        pooling: cls
        normalize: true
  ```

### SigLIP

Google's sigmoid-loss variant of CLIP. Trains with per-pair sigmoid instead of in-batch softmax, so pairwise similarity scores are better calibrated and the so400m/14 "shape-optimal" tower hits CLIP ViT-L accuracy at roughly SigLIP-Base cost. Pick SigLIP over CLIP when calibration matters or when you want the so400m sweet spot.

- **Checkpoints**: `google/siglip-base-patch16-256`, `google/siglip-so400m-patch14-224`, `google/siglip-so400m-patch14-384`, `google/siglip2-base-patch16-224`
- **Format / Driver**: `safetensors` / `huggingface` (`siglip`)
- **Devices**: CUDA (RTX 4090 class); base variants also fit on CPU.
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: ~0.8GB` (base) to `~2GB` (so400m) in bf16.
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-embedding
    driver: huggingface
    architecture: siglip
    model: google/siglip-base-patch16-256
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      params:
        pooling: cls
        normalize: true
  ```

### DINOv2

Meta's self-supervised ViT trained with masked-image / teacher-student distillation on curated LVD-142M. There is no text tower, so the embedding space is image-only — but the CLS token and patch features are strong off-the-shelf descriptors for retrieval, classification probes, and dense prediction. Pick DINOv2 when you don't need text alignment and want the best pure vision features; jump to `dinov2-giant` for best accuracy at ~4GB cuda.

- **Checkpoints**: `facebook/dinov2-base`, `facebook/dinov2-large`, `facebook/dinov2-giant`
- **Format / Driver**: `safetensors` / `huggingface` (`dinov2`)
- **Devices**: CPU / CUDA (RTX 4090 class). Giant is CUDA-only in practice (~4GB).
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: ~0.7GB` (base) to `~1.5GB` (large) to `~4GB` (giant) in bf16.
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-embedding
    driver: huggingface
    architecture: dinov2
    model: facebook/dinov2-base
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      params:
        pooling: cls
        normalize: true
  ```

### Llama Nemotron Embed VL

NVIDIA's VLM-based embedder — an Eagle-style stack that fuses SigLIP2 vision features into a Llama-3.2-1B decoder and reads out a 1.7B-parameter multimodal embedding. Pick this when you need compositional / caption-aware semantics that a plain dual-encoder misses, and you can afford a VLM-sized forward pass. Requires `trust_remote_code: true`.

- **Checkpoints**: `nvidia/llama-nemotron-embed-vl-1b-v2`
- **Format / Driver**: `safetensors` / `huggingface` (`auto`)
- **Devices**: CUDA (RTX 4090 class).
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: ~3-4GB` in bf16; an official FP8 checkpoint halves it.
- **License**: other (NVIDIA Open Model License)
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-embedding
    driver: huggingface
    architecture: auto
    model:
      provider: huggingface
      repository: nvidia/llama-nemotron-embed-vl-1b-v2
      trust_remote_code: true
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      params:
        pooling: cls
        normalize: true
  ```
