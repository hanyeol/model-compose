# image-segmentation

Segment one or many objects in an image into pixel-accurate masks — either automatically (dense "segment everything") or driven by point / box prompts. Output is a list of mask + metadata entries.

### SAM 2

Meta's Segment Anything Model 2 with a Hiera image backbone. SAM 2 is prompt-driven (points, boxes) and also exposes an "automatic" mode that proposes masks across the whole frame. The supported entry wraps Ultralytics' `sam2_b.pt` mirror (~80M params); prompts are optional, so leaving them off produces a full scene segmentation.

- **Checkpoints**: `sam2_b.pt` (Ultralytics mirror)
- **Format / Driver**: `pt` / `custom` (`sam`)
- **Devices**: CUDA (RTX 4090 class). Base variant also fits CPU for small inputs.
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: ~0.5GB` in bf16 (base).
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-segmentation
    driver: custom
    family: sam
    model:
      provider: local
      path: ./models/sam2_b.pt
      url: https://github.com/ultralytics/assets/releases/download/v8.3.0/sam2_b.pt
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      box_prompt: ${input.box_prompt as json}
      max_segment_count: ${input.max_segment_count | 100}
      return_mask: ${input.return_mask as boolean | true}
      params:
        min_confidence: ${input.min_confidence | 0.5}
        min_area: ${input.min_area as integer}
  ```
