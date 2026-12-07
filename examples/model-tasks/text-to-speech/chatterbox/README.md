# Text-to-Speech Example (Chatterbox)

This example synthesizes English speech locally with Resemble AI's open-weight Chatterbox TTS model. Chatterbox runs on CPU or GPU, ships with a built-in speaker, and supports zero-shot voice cloning from a short reference clip — all exposed here as two workflows that share the same loaded model.

## Prerequisites

- model-compose installed and available in your PATH
- Sufficient resources to run Chatterbox (recommended: 8GB+ RAM; GPU strongly recommended)
- Internet connection for the initial model download (the `chatterbox-tts` package fetches weights on first use)

## How to Run

1. Start the service:
   ```bash
   model-compose up
   ```

2. Run the default workflow — default speaker:

   **Using API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"text": "Hello from Chatterbox, an open-weight on-device voice."}}' \
     -o output.wav

   # Tune emotional range and classifier-free guidance
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"text": "Oh wow, that was incredible!", "exaggeration": 0.8, "cfg_weight": 0.3}}' \
     -o output.wav
   ```

3. Run the cloning workflow — speak `text` in the voice of a reference clip:

   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "workflow_id=clone" \
     -F "ref=@/path/to/speaker.wav" \
     -F 'input={"text": "This is my cloned voice reading a new line.", "reference_audio": "@ref"}' \
     -o output.wav
   ```

   **Using Web UI:**
   - Open http://localhost:8081
   - Pick either workflow
   - For `clone`, upload a `reference_audio` clip of 5+ seconds
   - Click "Run Workflow" to receive a `.wav` file back

## Component Details

- **Model**: [ResembleAI/chatterbox](https://huggingface.co/ResembleAI/chatterbox)
- **Family**: `chatterbox` (custom driver)
- **Weights**: Auto-downloaded on first use by the `chatterbox-tts` package; the `model:` field in the YAML is a documentation pointer only.
- **Backbone**: 0.5B Llama-based TTS with a Perth watermarker
- **Languages**: English
- **Sample rate**: 24 kHz
- **License**: MIT

### Actions

The component exposes two actions that share the same loaded model:

- `generate-voice` (method: `generate`) — reads `text` with Chatterbox's built-in English speaker
- `clone-voice` (method: `clone`) — reads `text` in the voice of a reference clip (zero-shot)

### Input Parameters

#### `generate` workflow

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `text` | text | — | Text to synthesize |
| `exaggeration` | number | 0.5 | Emotional exaggeration; 0.0 is monotone, 1.0 is dramatic |
| `cfg_weight` | number | 0.5 | Classifier-free guidance weight; lower = more neutral, higher = tighter prompt adherence |
| `temperature` | number | 0.8 | Sampling temperature controlling speech variation |

#### `clone` workflow

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `text` | text | — | Text to synthesize in the cloned voice |
| `reference_audio` | audio | — | Reference clip to clone. 5+ seconds of clean speech is recommended |
| `exaggeration` | number | 0.5 | Same as above |
| `cfg_weight` | number | 0.5 | Same as above |
| `temperature` | number | 0.8 | Same as above |

## Tips

- **Reference length matters**: 5–15 seconds of clean, single-speaker audio clones best. Noisy or multi-speaker clips produce drift.
- **Pair `exaggeration` with `cfg_weight`**: For very expressive clones (`exaggeration` 0.7–1.0), drop `cfg_weight` to 0.3 to counteract the faster pace that high exaggeration introduces.
- **GPU is strongly recommended**: Set `device: cuda` for near real-time synthesis. CPU works but is several times slower than Kokoro on the same hardware — Chatterbox is a 0.5B model, not a 82M one.
- **Short lines first**: Validate your `exaggeration` / `cfg_weight` settings with one-sentence prompts before synthesizing paragraphs.

## Troubleshooting

- **First request is slow**: The initial `from_pretrained` call downloads the Chatterbox weights (~1 GB) and warms up the Llama backbone. Subsequent calls reuse the loaded model.
- **Cloning sounds generic**: The reference clip is too short, too noisy, or contains multiple speakers. Use a 5+ second clean mono WAV.
- **Pace is too fast on expressive lines**: Lower `cfg_weight` toward 0.3 while keeping `exaggeration` high.
- **Out of memory on CUDA**: Chatterbox is roughly 1 GB in fp16 plus activation memory for long inputs. Lower `max_concurrent_count` and split long inputs sentence-by-sentence.

## Related Examples

- `text-to-speech/kokoro`: 82M on-device model for fast CPU synthesis with curated voices
- `text-to-speech/fireredtts3-clone`: Larger zero-shot cloning model with multilingual support
- `text-to-speech/cosyvoice-clone`: Alternative zero-shot cloning backbone
