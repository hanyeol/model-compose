# Fun-ASR Speech-to-Text Example

This example transcribes speech with Alibaba Tongyi Lab's [FunAudioLLM](https://github.com/FunAudioLLM) Fun-ASR stack, running through model-compose's `speech-to-text` task (family `fun-asr`). Fun-ASR packages a multilingual ASR model together with optional VAD (`fsmn-vad`) and punctuation (`ct-punc`) models that enable per-sentence timestamps when wired up.

## Overview

- **Family**: `fun-asr` (custom driver)
- **Default model**: `FunAudioLLM/Fun-ASR-MLT-Nano-2512` (multilingual "Nano"; covers Chinese, English, and 30+ other languages)
- **Auxiliary models**: `fsmn-vad` (voice activity detection), `ct-punc` (punctuation + sentence splitting)
- **License**: Apache-2.0 (model checkpoints hosted under FunAudioLLM on HuggingFace)

## Preparation

- model-compose installed and on your PATH
- `funasr>=1.3.26`, `torch`, `torchaudio`, `numpy`, `soxr` are pulled automatically on first run
- GPU recommended for long audio (`large` recordings); CPU works for short clips
- First run downloads the Fun-ASR checkpoint plus VAD and punctuation sub-models from the HuggingFace Hub

## How to Run

Start the controller:

```bash
model-compose up
```

Transcribe an audio file (auto-detect language):

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -F "audio=@/path/to/speech.wav" \
  -F 'input={"audio": "@audio"}'
```

With an explicit ISO language code and per-sentence timestamps:

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -F "audio=@/path/to/speech.wav" \
  -F 'input={"audio": "@audio", "language": "en", "return_timestamps": true}'
```

Or open the Gradio UI at http://localhost:8081 and upload audio.

## Workflow

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `audio` | audio (file) | yes | - | Audio to transcribe |
| `language` | text | no | auto | ISO language code (`en`, `ko`, `ja`, `zh`, ...); the driver translates it to Fun-ASR's native Chinese language name |
| `return_timestamps` | boolean | no | `false` | Return per-sentence timestamps instead of a single text blob |

Output:

| Field | Type | Description |
|-------|------|-------------|
| `transcription` | text | Transcribed text, or a list of sentence segments when `return_timestamps` is true |

## Tips

- Language codes passed to the workflow are ISO-639-1 (`en`, `ko`, `ja`, `zh`, `vi`, `th`, ...). The driver maps them to the Chinese names Fun-ASR expects internally (e.g. `en` -> `英文`). To add a language, extend the map in the Fun-ASR driver source.
- Sentence-level timestamps are only populated when the punctuation model is enabled (`punctuation: true` in `model-compose.yml`); without it, you get a single segment covering the whole utterance.
- Inverse text normalization (`inverse_text_normalization: true`) converts spoken numerals and dates into their written forms (e.g. "twenty five" -> "25"). Disable it if you want the raw spoken transcript.
- `span` (restricting decoding to a time window) is **not** supported by this driver; if you need that, transcode or clip the audio beforehand.
- For short-form streaming / token-level incremental output, prefer the `faster-whisper` or `crisper-whisper` sibling examples — Fun-ASR emits a finalized transcript per utterance.
