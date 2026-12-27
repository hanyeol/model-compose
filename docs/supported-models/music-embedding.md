# music-embedding

Encode a music recording into a fixed-size vector for sample-level identification, cover detection, and audio similarity search.

### Sample ID

Self-supervised audio embedding model trained for sample-identification retrieval — given a short query, find the source recording it was sampled from. The default checkpoint is downloaded from Zenodo on first use (~200 MB) and cached inside the installed `sampleid` package; the upstream package pins deps that collide with the main install, so model-compose runs it under an isolated virtualenv.

- **Checkpoints**: Zenodo bundle auto-downloaded by the `sampleid` package (no HF repo)
- **Format / Driver**: `pt` / `custom` (`sampleid`)
- **Devices**: CPU / CUDA (RTX 4090 class)
- **Runtime**: `virtualenv`
- **Demands (estimated)**: `cuda: <1GB` / `cpu: <1GB`
- **License**: cc-by-4.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: music-embedding
    driver: custom
    family: sampleid
    device: auto
    max_concurrent_count: 1
    runtime:
      type: virtualenv
      driver: python
      path: .venv/sampleid
    action:
      audio: ${input.audio as audio}
      params:
        normalize: ${input.normalize as boolean | true}
  ```
