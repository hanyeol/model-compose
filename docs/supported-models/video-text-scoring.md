# `video-text-scoring`

Score a video against one or more text prompts and return cosine similarity (and optionally a softmax over candidates). Use this task — not `video-embedding` + `text-embedding` + manual dot product — because X-CLIP conditions the text embedding on the video via its cross-frame module; the paired scores are not reproducible by encoding each side independently.

### X-CLIP

Microsoft's video-language contrastive model with a ViT image tower and a multi-frame integration transformer. The forward pass conditions text embeddings on the video, so pairwise video-caption scores capture temporal-visual grounding that a stock dual-encoder loses. The base/16 zero-shot checkpoint expects 32 frames at 224x224; the base/32 variant takes 8 frames and is lighter.

- **Checkpoints**: `microsoft/xclip-base-patch16-zero-shot`
- **Format / Driver**: `safetensors` / `huggingface` (`xclip`)
- **Devices**: CPU / CUDA (RTX 4090)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: ~1GB` (178M params) in bf16.
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: video-text-scoring
    driver: huggingface
    architecture: xclip
    model: microsoft/xclip-base-patch16-zero-shot
    device: cuda
    max_concurrent_count: 1
    action:
      video: ${input.video as video}
      text: ${input.text}
  ```
