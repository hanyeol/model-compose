# `face-emotion-classification`

Classifies the dominant facial expression in a tightly cropped face image. For a full-scene input, pair this with `face-detection` upstream and pass each detected crop into the component.

### HSEmotion

HSEmotion (Savchenko) — an EfficientNet-B0 trained on AffectNet with 8-class emotion labels. Distributed as a single ONNX file (`enet_b0_8_best_afew.onnx`, ~16 MB) that the driver downloads from the author's GitHub release on first run.

- **Checkpoints**: `enet_b0_8_best_afew.onnx` (auto-downloaded)
- **Format / Driver**: `onnx` / `custom` (`hsemotion`)
- **Devices**: CPU (most runtime providers also pick up CUDA / CoreML automatically)
- **Runtime**: `native` (default) — no virtualenv required.
- **Demands (estimated)**: tiny — ~16 MB CPU for the 5 M-parameter EfficientNet-B0.
- **License**: Apache-2.0.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: face-emotion-classification
    driver: custom
    family: hsemotion
    device: cpu
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      return_probabilities: true
  ```
