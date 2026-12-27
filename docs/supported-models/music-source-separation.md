# music-source-separation

Split a music mix into per-instrument stems (vocals, drums, bass, other). All families below load through `task: music-source-separation` with `driver: custom`; stems are selected per-call via `params.stems`.

### Demucs

Meta's hybrid time/spectral separator (v4 Hybrid Transformer Demucs). The `htdemucs_ft` fine-tuned checkpoint is the default — pick this when you want a battle-tested 4-stem (`drums`, `bass`, `vocals`, `other`) separator that runs comfortably on CPU and benefits from GPU for long tracks.

- **Checkpoints**: `htdemucs_ft` (default), `htdemucs`, `mdx_extra`
- **Format / Driver**: `pth` / `custom` (`demucs`)
- **Devices**: CPU / CUDA (RTX 4090 class). MPS is unsupported for `htdemucs_ft`.
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 3GB` / `cpu: 2GB`
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: music-source-separation
    driver: custom
    family: demucs
    # model: htdemucs_ft  # default; also htdemucs, mdx_extra
    device: cuda
    max_concurrent_count: 1
    action:
      audio: ${input.audio as audio}
      params:
        stems: [ vocals ]
        overlap: ${input.overlap | 0.25}
        shifts: ${input.shifts | 1}
  ```

### MDX23C

aufr33 / jarredou's MDX23C architecture, most notably the DrumSep checkpoint that splits a drum stem into kick, snare, toms, hi-hat, ride, and crash. Pick this when you need per-piece drum separation rather than Demucs' coarse `drums` stem.

- **Checkpoints**: `Politrees/UVR_resources` → `models/MDX23C/MDX23C-DrumSep-aufr33-jarredou.ckpt`
- **Format / Driver**: `ckpt` / `custom` (`mdx23c`)
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 4GB`
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: music-source-separation
    driver: custom
    family: mdx23c
    model:
      provider: huggingface
      repository: Politrees/UVR_resources
      filename: models/MDX23C/MDX23C-DrumSep-aufr33-jarredou.ckpt
    instruments: [ Kick, Snare, Toms, Hh, Ride, Crash ]
    max_concurrent_count: 1
    action:
      audio: ${input.audio as audio}
      params:
        num_overlap: ${input.num_overlap | 4}
  ```

### MDX-Net (UVR-MDX-NET)

Ultimate Vocal Remover's ONNX-exported MDX-Net checkpoints (the `UVR-MDX-NET-Inst_HQ_3`, `Inst_Main`, `KARA_2` family). Pick this when you want a fast 2-stem vocal/instrumental split that runs on CPU — the ONNX export is also the lightest-weight option in this task family.

- **Checkpoints**: `Politrees/UVR_resources` → `models/MDX_Net_Models/UVR-MDX-NET-Inst_HQ_3.onnx` (swap filename for `UVR-MDX-NET-Inst_Main.onnx`, `UVR_MDXNET_KARA_2.onnx`, etc.)
- **Format / Driver**: `onnx` / `custom` (`mdx-net`)
- **Devices**: CPU / CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 2GB` / `cpu: 1GB`
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: music-source-separation
    driver: custom
    family: mdx-net
    model:
      provider: huggingface
      repository: Politrees/UVR_resources
      filename: models/MDX_Net_Models/UVR-MDX-NET-Inst_HQ_3.onnx
    max_concurrent_count: 1
    action:
      audio: ${input.audio as audio}
      params:
        stems: [ vocals, instrumental ]
  ```

### BS-Roformer

Band-split Transformer separator from the KimberleyJensen / UVR community (`MelBandRoformer4StemFT` and related checkpoints). Pick this when you want state-of-the-art SDR on 4-stem separation — note that the ckpt alone is not enough: the YAML must declare the full `params:` architecture block matching the checkpoint's training config, or load fails with a state-dict shape error.

- **Checkpoints**: `KimberleyJensen/MelBandRoformer4StemFT` and other UVR-community BS-Roformer ckpts
- **Format / Driver**: `ckpt` / `custom` (`bs-roformer`)
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 6GB`
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: music-source-separation
    driver: custom
    family: bs-roformer
    model:
      provider: huggingface
      repository: KimberleyJensen/MelBandRoformer4StemFT
      filename: MelBandRoformer.ckpt
    stems: [ vocals, drums, bass, other ]
    # Full architecture hyperparameters (dim, depth, num_bands, stft_*, ...) MUST be declared
    # here — see examples/model-tasks/music-source-separation/bs-roformer/model-compose.yml.
    params: { ... }
    max_concurrent_count: 1
    action:
      audio: ${input.audio as audio}
  ```

> The `params:` architecture block is checkpoint-specific and too large to inline here. Copy the block verbatim from the example YAML and change only values that mirror your checkpoint's training config — mismatched fields fail at startup.

### Mel-Band-Roformer

Vocal-specialized variant of BS-Roformer trained by KimberleyJensen. Pick this when vocals are the only target stem you need and you want the current best open SDR. Same caveat as BS-Roformer: the `params:` block must match the checkpoint's `MelBandRoformer()` training config exactly.

- **Checkpoints**: `KimberleyJensen/Mel-Band-Roformer-Vocal-Model` → `MelBandRoformer.ckpt`
- **Format / Driver**: `ckpt` / `custom` (`mel-band-roformer`)
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 6GB`
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: music-source-separation
    driver: custom
    family: mel-band-roformer
    model:
      provider: huggingface
      repository: KimberleyJensen/Mel-Band-Roformer-Vocal-Model
      filename: MelBandRoformer.ckpt
    stems: [ vocals ]
    # Full MelBandRoformer() architecture block (dim, depth, num_bands, stft_*, flash_attn, ...)
    # MUST be declared here — see examples/model-tasks/music-source-separation/mel-band-roformer/model-compose.yml.
    params: { ... }
    max_concurrent_count: 1
    action:
      audio: ${input.audio as audio}
  ```

> The full `MelBandRoformer()` hyperparameter block (`dim`, `depth`, `num_bands`, `stft_n_fft`, `stft_hop_length`, `flash_attn`, …) is model-specific. Do not inline it here — copy from the companion example YAML and keep values aligned with the checkpoint.
