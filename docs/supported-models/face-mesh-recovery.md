# `face-mesh-recovery`

Custom family: `gnm` (single image -> GNM Head mesh parameters + 729 dense facial landmarks). Chains Google's GLR (landmark regressor) and GMR (mesh regressor) in one feed-forward pass per image.

---

### GNM

Google's GNM Head Prediction stack. The IterativeDetector produces a tight face box from GLR, the landmark regressor emits 729 dense 2D landmarks with per-point uncertainty, and the mesh regressor returns GNM Head identity, expression, per-joint axis-angle rotations, and camera-space translation. Preset `vit-large` is the accurate variant; `edge-xxs` is a lightweight GLR for the detector-only path (GMR is `vit-large` only).

- **Checkpoints**: `google/glr-v4`, `google/gmr-v4` on the HuggingFace CDN. Auto-downloaded by `gnm.*.from_remote()` on first use; cache directory is the component's `model.path` (falls back to model-compose's shared cache root at `<cache>/gnm/prediction/`).
- **Format / Driver**: `tflite` / `custom` (`gnm`)
- **Devices**: CPU (default); CUDA supported through JAX when `jax[cuda12]` is present.
- **Runtime**: `virtualenv` (upstream `google-gnm` pins Python >= 3.12 and ships git-only)
- **Demands (estimated)**: ~1-2 GB RAM steady-state per preset pair (vit-large GLR + vit-large GMR); negligible VRAM on CPU, under 2 GB VRAM on CUDA.
- **License**: Apache 2.0 (model + weights)
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: face-mesh-recovery
    driver: custom
    family: gnm
    device: auto
    landmark_preset: vit-large   # or edge-xxs for a lightweight detector
    mesh_preset: vit-large
    runtime: virtualenv
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      return_landmarks: ${input.return_landmarks as boolean | true}
      return_landmark_sigmas: ${input.return_landmark_sigmas as boolean | false}
      return_mesh_params: ${input.return_mesh_params as boolean | true}
      return_bounding_box: ${input.return_bounding_box as boolean | true}
      params:
        min_confidence: ${input.min_confidence as number | 0.5}
  ```
