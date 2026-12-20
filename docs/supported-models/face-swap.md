# `face-swap`

Face swap replaces faces in a target image with the identity from a source image. model-compose supports the InsightFace `inswapper_128` pipeline — an ONNX swapper paired with the `buffalo_l` detector.

### InsightFace InSwapper

The 128-px `inswapper_128.onnx` model (released by Ezio Ruan on HuggingFace) is the de-facto open-source face swapper. model-compose downloads it on first use and runs the `buffalo_l` detector for face alignment on both source and target.

- **Checkpoints**: `ezioruan/inswapper_128.onnx` + detector bundle `buffalo_l`
- **Format / Driver**: `onnx` / `custom` (`insightface`)
- **Devices**: CPU / CUDA (RTX 4090)
- **Runtime**: `native` (default) — no virtualenv required.
- **Demands (estimated)**: ~550 MB CPU for `inswapper_128.onnx` plus the `buffalo_l` bundle (~300 MB).
- **License**: MIT.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: face-swap
    driver: custom
    family: insightface
    detector_model: buffalo_l
    device: cpu
    max_concurrent_count: 1
    action:
      source_image: ${input.source_image as image}
      target_image: ${input.target_image as image}
      swap_all_faces: true
  ```
