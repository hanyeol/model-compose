# music-generation

Compose music from text prompts, lyrics, or MIDI scores. All families below load through `task: music-generation` with `driver: custom`; ACE-Step and YuE2 require an isolated virtualenv.

### ACE-Step

Latent diffusion music generator (Apache-2.0) that composes vocal-plus-instrumental songs from a style prompt and optional lyrics. Pick this when you want fast, open-weight song generation with explicit BPM and duration control — the `acestep-v15-turbo` preset is the distilled fast variant.

- **Checkpoints**: driver auto-downloads the ACE-Step 1.5 bundle into the configured `model:` directory
- **Format / Driver**: `safetensors` / `custom` (`ace-step`)
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `virtualenv`
- **Demands (estimated)**: `cuda: 10GB` (bf16 bundle at the turbo preset)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: music-generation
    driver: custom
    family: ace-step
    model:
      provider: local
      path: ./models
    device: auto
    preset: acestep-v15-turbo
    runtime: virtualenv
    max_concurrent_count: 1
    action:
      prompt: ${input.prompt as text}
      lyrics: ${input.lyrics as text}
      params:
        duration: ${input.duration as integer | 30}
        bpm: ${input.bpm as integer | 120}
        inference_steps: 8
        guidance_scale: 5.0
  ```

### YuE2

MAP's 3B autoregressive song generator that plans an ABC-notation score and renders audio with a learned VAE decoder. Pick this when you want editable score output alongside audio (chain-of-thought `cot_mode: full`) or when you need the `cover`/`score` actions in addition to vanilla `generate`.

- **Checkpoints**: `m-a-p/YuE2-3B` (+ `m-a-p/YuE2-Vae` for the decoder)
- **Format / Driver**: `safetensors` / `custom` (`yue2`)
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `virtualenv`
- **Demands (estimated)**: `cuda: 24GB` (bf16, unquantized); ~14 GB with the `fp8` quantization recipe
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: music-generation
    driver: custom
    family: yue2
    model: m-a-p/YuE2-3B
    runtime: virtualenv
    max_concurrent_count: 1
    actions:
      - id: generate
        method: generate
        style: ${input.style as text}
        lyrics: ${input.lyrics as text}
        seed: ${input.seed as integer | 831001}
        params:
          cot_mode: ${input.cot_mode as select/full,melody,off | full}
  ```

### MIDI-DDSP

Magenta's hierarchical MIDI synthesizer — a DDSP-based decoder that renders a monophonic MIDI file into expressive URMP-instrument audio. Pick this when you have a MIDI score and want a specific orchestral instrument timbre rather than a from-scratch composition.

- **Checkpoints**: Magenta `midi-ddsp` URMP bundle (run `midi_ddsp_download_model_weights` from the `midi-ddsp` package — HF Hub does not mirror these weights)
- **Format / Driver**: `pt` / `custom` (`midi-ddsp`)
- **Devices**: CPU / CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 2GB` / `cpu: 2GB`
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: music-generation
    driver: custom
    family: midi-ddsp
    model:
      provider: local
      path: ./models
    device: auto
    max_concurrent_count: 1
    action:
      midi: ${input.midi as file}
      instrument: ${input.instrument as select/violin,viola,cello,double-bass,flute,oboe,clarinet,saxophone,bassoon,trumpet,horn,trombone,tuba | violin}
      params:
        pitch_offset: ${input.pitch_offset as integer | 0}
        speed_rate:   ${input.speed_rate as number | 1.0}
  ```

### MiniMax-Music3

MiniMax's diffusers-based `MiniMaxMusic3ModularPipeline` that generates full-length songs from a structured prompt and lyrics. Pick this when you want the strongest quality in the open-weight tier and have a 24 GB+ GPU — use `cpu_offload: model` (~22 GB) or `cpu_offload: sequential` (~8 GB) to fit smaller cards.

- **Checkpoints**: `MiniMaxAI/MiniMax-Music3`
- **Format / Driver**: `safetensors` / `custom` (`minimax-music3`)
- **Devices**: CUDA (RTX 4090 class, up to H200)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 40GB` (full-resident) / `cuda: 22GB` (`cpu_offload: model`) / `cuda: 8GB` (`cpu_offload: sequential`)
- **License**: other
- **YAML snippet**:
  ```yaml
  component:
    id: minimax-music3
    type: model
    task: music-generation
    driver: custom
    family: minimax-music3
    model: MiniMaxAI/MiniMax-Music3
    # cpu_offload: model        # ~22 GB with HF auto offload
    # cpu_offload: sequential   # ~8 GB with group offload of the language model
    max_concurrent_count: 1
    action:
      method: generate
      prompt: ${input.prompt as text}
      lyrics: ${input.lyrics as text}
      seed: ${input.seed as integer | 42}
      params:
        duration: ${input.duration as number | 60.0}
  ```
