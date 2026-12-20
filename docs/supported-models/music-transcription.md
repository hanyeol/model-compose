# music-transcription

Transcribe audio recordings into note events (and a MIDI file) with onset, offset, pitch, and velocity. All families below load through `task: music-transcription` with `driver: custom` and return a `{midi, notes, duration}` tuple selectable via `return_midi` / `return_notes` / `return_metadata` flags.

### Basic Pitch

Spotify's ICASSP 2022 polyphonic pitch estimator shipped as an ONNX bundle inside the `basic-pitch` package. Pick this when you want a small, CPU-friendly general-purpose transcriber for melodic instruments.

- **Checkpoints**: bundled with the `basic-pitch` package (no HF repo)
- **Format / Driver**: `onnx` / `custom` (`basic-pitch`)
- **Devices**: CPU
- **Runtime**: `native`
- **Demands (estimated)**: `cpu: <1GB`
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: music-transcription
    driver: custom
    family: basic-pitch
    device: auto
    max_concurrent_count: 1
    action:
      audio: ${input.audio as audio}
      return_midi:        ${input.return_midi as boolean | true}
      return_notes:       ${input.return_notes as boolean | true}
      return_metadata:    ${input.return_metadata as boolean | true}
      return_pitch_bends: ${input.return_pitch_bends as boolean | false}
      params:
        onset_threshold:     ${input.onset_threshold | 0.5}
        frame_threshold:     ${input.frame_threshold | 0.3}
        minimum_note_length: ${input.minimum_note_length | 58.0}
  ```

### Piano Transcription (Qiuqiang Kong)

ByteDance's high-resolution piano transcription model (ICASSP 2021). Reports note-F1 ≈ 0.968 and pedal-F1 ≈ 0.919 on the MAESTRO test split. Pick this when the input is solo piano and you want the highest-fidelity note/pedal transcription available open-source.

- **Checkpoints**: `note_F1=0.9677_pedal_F1=0.9186.pth` (downloaded from Zenodo by the `piano_transcription_inference` package on first use)
- **Format / Driver**: `pth` / `custom` (`piano-transcription`)
- **Devices**: CPU / CUDA (RTX 4090 class). GPU strongly recommended; CPU is 10–30x slower.
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: <1GB` / `cpu: 1GB`
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: music-transcription
    driver: custom
    family: piano-transcription
    device: auto
    max_concurrent_count: 1
    action:
      audio: ${input.audio as audio}
      return_midi:     ${input.return_midi as boolean | true}
      return_notes:    ${input.return_notes as boolean | true}
      return_metadata: ${input.return_metadata as boolean | true}
      params:
        # onset_threshold:        0.3
        # offset_threshold:       0.3
        # frame_threshold:        0.1
        # pedal_offset_threshold: 0.2
  ```

### GAME (openvpi)

openvpi's monophonic vocal transcription model. Ships as named `small` / `medium` / `large` bundles (ONNX zips from the v1.0.3 GitHub release) that the driver fetches on first run. Pick this when you need singing-voice note transcription with language-aware tokenization.

- **Checkpoints**: `small`, `medium` (default), `large` (bundle names, not HF repos)
- **Format / Driver**: `onnx` / `custom` (`game`)
- **Devices**: CPU / CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: <1GB` / `cpu: 1GB`
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: music-transcription
    driver: custom
    family: game
    model: medium
    device: auto
    max_concurrent_count: 1
    action:
      audio: ${input.audio as audio}
      language: ${input.language}
      return_midi:     ${input.return_midi as boolean | true}
      return_notes:    ${input.return_notes as boolean | true}
      return_metadata: ${input.return_metadata as boolean | true}
      params:
        # seg_threshold: 0.2
        # seg_radius:    2
        # est_threshold: 0.2
        # d3pm_steps:    5
  ```
