# `motion-generation`

Generate a 3D human motion sequence (joint positions, rotation matrices, foot-contact labels) from a text prompt. Custom family: `kimodo`. The driver returns an NPZ bundle intended to be wired into a downstream renderer (SMPL/SMPL-X/G1 humanoid).

---

### Kimodo

NVIDIA's ~0.3B motion-diffusion family — the SOMA presets target SMPL-H "SOMA" skeletons, SMPLX targets SMPL-X, and G1 targets the Unitree G1 humanoid retarget. Pick it when you need text-driven motion synthesis as a clean NPZ output (joint positions + rotation matrices + foot-contact labels). Setting only `preset:` auto-derives `model: nvidia/<preset>`.

- **Checkpoints**: `nvidia/Kimodo-SOMA-RP-v1.1`, `nvidia/Kimodo-SOMA-SEED-v1.1`, `nvidia/Kimodo-G1-RP-v1`, `nvidia/Kimodo-G1-SEED-v1`, `nvidia/Kimodo-SMPLX-RP-v1`
- **Format / Driver**: `safetensors` / `custom` (`kimodo`)
- **Devices**: CUDA (RTX 4090 — runs comfortably; `text_encoder_device: cpu` keeps VRAM under ~3 GB).
- **Runtime**: `native`.
- **Demands (estimated)**: ~2-4 GB CUDA at fp16 (0.3B motion diffusion plus text encoder).
- **License**: `other`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: motion-generation
    driver: custom
    family: kimodo
    preset: Kimodo-SOMA-RP-v1.1   # also: Kimodo-SOMA-SEED-v1.1, Kimodo-G1-RP-v1, Kimodo-G1-SEED-v1, Kimodo-SMPLX-RP-v1
    device: cuda
    # cfg_type: separated         # nocfg | regular | separated
    # text_encoder_device: cpu    # keeps VRAM under ~3 GB
    max_concurrent_count: 1
    action:
      prompt: ${input.prompt as text}
      seed: ${input.seed as integer}
      params:
        duration: ${input.duration as number | 4.0}
        num_samples: ${input.num_samples as integer | 1}
        diffusion_steps: ${input.diffusion_steps as integer | 10}
        cfg_weight: ${input.cfg_weight as number | 2.0}
        post_processing: ${input.post_processing as boolean | true}
  ```
