# Text-to-Speech Example (Kokoro 82M)

This example synthesizes speech locally with hexgrad's Kokoro 82M, an open-weight TTS model that fits on CPU and runs near real-time on a single core. Kokoro ships a curated voice pack and emphasizes natural prosody over expressive range.

## Prerequisites

- model-compose installed and available in your PATH
- Sufficient resources to run Kokoro 82M (recommended: 4GB+ RAM)
- Internet connection for the initial model download (~330 MB, plus voice packs)

## How to Run

1. Start the service:
   ```bash
   model-compose up
   ```

2. Run the workflow:

   **Using API:**
   ```bash
   # Default American-English female voice
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"text": "Hello from Kokoro, a compact on-device voice."}}' \
     -o output.wav

   # Pick a different voice and speed
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"text": "This line is read a bit faster, by a British male voice.", "voice": "bm_george", "speed": 1.15}}' \
     -o output.wav
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Enter the `text` to synthesize
   - Optionally change `voice` (e.g. `af_heart`, `am_michael`, `bf_emma`, `bm_george`) or `speed`
   - Click "Run Workflow" to receive a `.wav` file back

## Component Details

- **Model**: [hexgrad/Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M)
- **Family**: `kokoro` (custom driver)
- **Parameters**: 82 million — runs real-time on CPU
- **Sample rate**: 24 kHz
- **Languages**: English (American + British); community voice packs cover additional languages
- **License**: Apache-2.0

### Input Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `text` | text | — | Text to synthesize |
| `voice` | text | `af_heart` | Kokoro voice ID (e.g. `af_bella`, `am_michael`, `bf_isabella`, `bm_george`) |
| `speed` | number | 1.0 | Speech rate multiplier; 1.0 is natural, raise for faster narration |

### Voice ID Naming

Voices follow the pattern `<accent><gender>_<name>`:

- Accent: `a` (American English), `b` (British English)
- Gender: `f` (female), `m` (male)
- Name: short handle (e.g. `heart`, `bella`, `michael`, `george`)

See the Kokoro model card for the full catalog, including non-English voices.

## Tips

- **Short lines sound best**: Kokoro excels at conversational-length segments. For paragraphs, split on sentence boundaries and concatenate.
- **Pronunciation hints**: Kokoro reads punctuation naturally; use commas and periods to shape phrasing. Explicit IPA is not supported.
- **GPU is optional**: Switch to `device: cuda` for lower latency on batched requests, but CPU is already real-time for single utterances.

## Troubleshooting

- **Missing voice**: If a `voice` ID is unknown, the driver reports the available set. Make sure the voice is available in your Kokoro version.
- **Slow first request**: Initial weight download (~330 MB) and voice-pack load can take a minute; subsequent runs reuse the cache.
- **Robotic prosody on long inputs**: Break the text into sentence-length chunks and call the workflow once per chunk.
