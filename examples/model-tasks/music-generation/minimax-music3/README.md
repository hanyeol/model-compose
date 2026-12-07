# Music Generation (MiniMax-Music3) Model Task Example

This example demonstrates how to generate songs with MiniMax-Music3, running locally via model-compose's built-in model task functionality. MiniMax-Music3 accepts a structured text prompt (genre, BPM, key, mood, vocals, arrangement) and optional lyrics with section tags, producing full-length vocal tracks up to 300 seconds.

## Overview

This example exposes a single `generate` workflow against a MiniMax-Music3 component. Lyrics are optional — provide them when you want sung vocals, or omit the field for instrumental output driven by the prompt alone.

## Preparation

### Prerequisites

- model-compose installed and available in your PATH
- NVIDIA GPU with CUDA support
  - Full on-GPU: ~40 GB VRAM
  - With `cpu_offload: model`: ~22 GB VRAM (Hugging Face auto offload)
  - With `cpu_offload: sequential`: ~8 GB VRAM (group offload of the language model, slowest)
- Python 3.12 environment (dependencies installed automatically on first run)
- ~25 GB of disk space for the model weights (downloaded from Hugging Face on first use)

### Environment Configuration

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/music-generation/minimax-music3
   ```

2. No additional environment configuration required — models and dependencies are managed automatically.

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```

2. **Run the "generate" workflow (default):**

   **Using API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{
       "input": {
         "prompt": "Genre: dream pop. BPM: 92. Key: A minor. Mood: wistful, nocturnal. Vocals: female lead, airy. Arrangement: shimmering synth pads, reverb-drenched guitar, soft drum machine.",
         "lyrics": "[verse]\nMidnight neon on the glass\n[chorus]\nHold me til the moment pass",
         "duration": 60
       }
     }'
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Fill in the structured prompt and (optional) lyrics, then click "Run Workflow"

   **Using CLI:**
   ```bash
   model-compose run --input '{"prompt": "Genre: dream pop. BPM: 92. Key: A minor. ...", "lyrics": "[verse]\n..."}'
   ```

## Component Details

### MiniMax-Music3 Music Generation Component
- **Type**: Model component with `music-generation` task
- **Driver / Family**: `custom` / `minimax-music3`
- **Model**: `MiniMaxAI/MiniMax-Music3`
- **Pipeline**: diffusers `MiniMaxMusic3ModularPipeline`
- **Device**: `cuda`
- **Output Format**: WAV audio
- **Concurrency**: 1 (single request at a time)

### Model Information: MiniMax-Music3
- **Developer**: MiniMax AI (see the Hugging Face model card for license — typically research / non-commercial; verify before production use)
- **Type**: Diffusion-based text-to-music model with a language-model conditioning branch
- **Max duration**: 300 seconds
- **Prompt format**: Free-form text, but strongly biased toward a structured layout listing Genre, BPM, Key, Mood, Vocals, and Arrangement
- **Lyric tags**: `[verse]`, `[chorus]`, `[bridge]` segment the vocal line; omit lyrics for instrumental output

## Workflow Details

### "Generate" Workflow (Default)

**Description**: Compose a song from a structured prompt and optional lyrics.

#### Input Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `prompt` | text | Yes | - | Structured description covering genre, BPM, key, mood, vocals, and arrangement |
| `lyrics` | text | No | - | Lyrics with `[verse]`, `[chorus]`, `[bridge]` section tags; omit for instrumental |
| `duration` | number | No | `60.0` | Target song length in seconds, up to `300.0` |
| `seed` | integer | No | `42` | Random seed for reproducibility |

#### Output Format

| Field | Type | Description |
|-------|------|-------------|
| - | audio | Generated song (WAV) |

## System Requirements

### Minimum Requirements
- **GPU**: NVIDIA GPU with CUDA; 24 GB VRAM for `cpu_offload: model`, 8 GB for `cpu_offload: sequential`
- **RAM**: 32 GB recommended (more helpful when using sequential offload)
- **Disk Space**: 25 GB+ for the model weights
- **Internet**: Required for the initial Hugging Face download only

### Performance Notes
- First run downloads the model weights from Hugging Face (~25 GB)
- Sequential offload trades speed for VRAM — expect several minutes per 60-second clip on 8 GB cards
- Single concurrent request per component to prevent VRAM exhaustion

## Customization

### Reducing VRAM Usage
```yaml
component:
  cpu_offload: model        # ~22 GB with HF auto offload
  # cpu_offload: sequential # ~8 GB with group offload of the language model
```

### Longer Tracks
```yaml
component:
  action:
    method: generate
    prompt: ${input.prompt as text}
    lyrics: ${input.lyrics as text}
    params:
      duration: 180   # up to 300 seconds
```

## Troubleshooting

- **CUDA out of memory**: Enable `cpu_offload: model` first; if that still OOMs, switch to `cpu_offload: sequential`. Also lower `duration` — a 300-second clip holds much larger activation tensors than a 60-second one.
- **Vocals ignored or garbled**: Confirm every lyric section starts with a tag on its own line (`[verse]`, `[chorus]`, or `[bridge]`). Unlabeled text is typically dropped or mixed into the previous section.
- **Prompt has little effect**: Match the structured layout (`Genre: ... BPM: ... Key: ...`). Free-form descriptions without those keys steer the model much less reliably.

## Related Examples

- **[yue2](../yue2/)**: Local song generation with YuE2 (symbolic score + acoustic synthesis)
- **[music-source-separation](../../music-source-separation/)**: Split a mixed recording into stems
- **[music-transcription](../../music-transcription/)**: Transcribe recordings into musical notation
