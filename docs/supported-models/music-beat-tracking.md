# music-beat-tracking

Detect beat and downbeat positions in a music recording. Returns beat times (and optional downbeat flags) in seconds, suitable for tempo estimation, beat-synced rendering, or DAW alignment.

### Beat This!

The ISMIR 2024 transformer-based beat and downbeat tracker from the Linz / JKU team, licensed CC-BY-4.0. Pick this when you want a current SOTA beat tracker that runs on CPU for short clips and benefits from CUDA/MPS for long recordings; enable the optional madmom DBN post-processor when you need tempo-consistent beat refinement.

- **Checkpoints**: `final0` (default) / `final1` / `final2` (~78 MB each); `small0` / `small1` / `small2` (~8 MB compact variants)
- **Format / Driver**: `pt` / `custom` (`beat-this`)
- **Devices**: CPU / CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: <1GB` / `cpu: <1GB`
- **License**: cc-by-4.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: music-beat-tracking
    driver: custom
    family: beat-this
    # model: final0            # default; also final1/2 and small0/1/2
    device: auto
    dbn: false                 # true requires madmom installed separately
    # precision: float16       # optional fp16 on CUDA
    max_concurrent_count: 1
    action:
      audio: ${input.audio as audio}
      return_metadata: ${input.return_metadata as boolean | true}
  ```
