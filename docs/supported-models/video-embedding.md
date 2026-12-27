# `video-embedding`

Encode a video clip into a fixed-length vector for retrieval, clustering, or action-similarity search. Pick X-CLIP when the vector must live in the same joint space as a text encoder (so you can search videos by natural-language query); pick VideoMAE when you only need pure video-to-video similarity and want a stronger self-supervised visual representation.

### X-CLIP

Microsoft's minimal extension of CLIP to video — a ViT image tower plus a multi-frame integration transformer trained contrastively on (video, text) pairs. The resulting 512-d vector lives in the same joint space as X-CLIP's text encoder, so downstream code can score it against text embeddings without any per-video re-encoding. The base/16 zero-shot checkpoint expects 32 frames at 224x224.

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
    task: video-embedding
    driver: huggingface
    architecture: xclip
    model: microsoft/xclip-base-patch16-zero-shot
    device: cuda
    max_concurrent_count: 1
    action:
      video: ${input.video as video}
  ```

### VideoMAE

Nanjing University MCG's "Masked Autoencoders are Data-Efficient Learners for Self-Supervised Video Pre-Training" — a ViT backbone pre-trained on Kinetics-400 with a 90-95% tube-masking ratio. There is no text tower, so the embedding is a self-supervised representation of visual motion, well suited to action-similarity search and classifier probes but not to zero-shot text-to-video retrieval.

- **Checkpoints**: `MCG-NJU/videomae-base`, `MCG-NJU/videomae-large`
- **Format / Driver**: `safetensors` / `huggingface` (`videomae`)
- **Devices**: CPU / CUDA (RTX 4090)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: ~0.5GB` (base, 87M) to `~1.5GB` (large, ~300M) in bf16.
- **License**: cc-by-nc-4.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: video-embedding
    driver: huggingface
    architecture: videomae
    model: MCG-NJU/videomae-base
    device: cuda
    max_concurrent_count: 1
    action:
      video: ${input.video as video}
  ```
