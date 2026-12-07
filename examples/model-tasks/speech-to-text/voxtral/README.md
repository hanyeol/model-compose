# Speech-to-Text Example (Voxtral Small 24B)

This example transcribes audio using Mistral AI's Voxtral Small 24B, a multilingual speech-plus-language model, exposed through model-compose's built-in speech-to-text task with the `voxtral` architecture.

## Prerequisites

- model-compose installed and available in your PATH
- A GPU with 48GB+ VRAM is recommended for Voxtral Small 24B in bfloat16; or enable CPU offload / quantization for smaller cards
- A HuggingFace access token with access to `mistralai/Voxtral-Small-24B-2507`
- Internet connection for the initial model download (~48 GB)

### Gated Model: HuggingFace Access Token

**Voxtral Small 24B is gated.** Before running this example:

1. Visit https://huggingface.co/mistralai/Voxtral-Small-24B-2507 and accept Mistral's license terms.
2. Create a HuggingFace access token at https://huggingface.co/settings/tokens that has read access to gated models.
3. Export it in the shell that runs `model-compose`:
   ```bash
   export HF_TOKEN=hf_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
   ```

Without a valid `HF_TOKEN`, the initial weight download will fail with a 401/403 from HuggingFace Hub.

## How to Run

1. Start the service:
   ```bash
   HF_TOKEN=hf_xxx model-compose up
   ```

2. Run the workflow:

   **Using API:**
   ```bash
   # Transcribe in source language with auto language detection
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[audio]=@/path/to/audio.wav"

   # Translate non-English audio to English
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[audio]=@/path/to/korean.wav" \
     -F "input[task]=translate"
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload an audio file (WAV, MP3, FLAC, etc.)
   - Optionally set `language` (ISO 639-1 code) or switch `task` to `translate`
   - Click "Run Workflow"

## Component Details

- **Model**: [mistralai/Voxtral-Small-24B-2507](https://huggingface.co/mistralai/Voxtral-Small-24B-2507)
- **Architecture**: `voxtral` (24B multimodal speech-language model)
- **Languages**: Multilingual — strong on English, French, Spanish, German, Italian, Portuguese, Hindi, Arabic, Chinese
- **Modes**: `transcribe` (keep source language) and `translate` (output English)
- **License**: Mistral Community License (check the model card for commercial terms)

### Input Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `audio` | audio | — | Audio file to transcribe (WAV, MP3, FLAC, etc.) |
| `language` | text | (auto) | Source language as ISO 639-1 code; omit for auto-detection |
| `task` | select | `transcribe` | `transcribe` keeps the source language; `translate` emits English |

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `transcription` | json | Transcript text with per-segment timestamps |

## Tips

- **Long-form audio**: Voxtral handles long clips natively — files beyond 30 seconds are segmented automatically.
- **Code-switching**: Mixed-language audio transcribes well without setting `language`; auto-detection picks the dominant segment language.
- **Smaller variant**: For 16 GB VRAM targets, switch the model to `mistralai/Voxtral-Mini-3B-2507` (also gated).

## Troubleshooting

- **HTTP 401/403 on model download**: `HF_TOKEN` is missing, invalid, or the license has not been accepted on HuggingFace.
- **Out of memory**: Add `cpu_offload: model` to the component, enable 4-bit quantization, or move to the 3B Voxtral-Mini variant.
- **Slow first request**: Initial weight download (~48 GB) and pipeline construction take several minutes on first startup; subsequent runs reuse the cache.
