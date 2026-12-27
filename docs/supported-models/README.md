# model-compose Supported Models

Per-task documentation for models that model-compose can load. Each file covers one task and lists the model families supported by that task, with:

- **Brief description** — what the model does, its origin, and when to pick it.
- **Checkpoints** — HuggingFace repo IDs or local paths the driver can load.
- **Format / Driver** — weight format (`safetensors`, `gguf`, `onnx`, `pth`, etc.) and inference backend (`huggingface`, `vllm`, `sglang`, `llamacpp`, `custom`).
- **Devices** — hardware tiers where the model runs (CPU, RTX 4090 class, H200, etc.).
- **Runtime** — whether a `virtualenv` isolated runtime is required.
- **Demands (estimated)** — per-device memory required at load time. Used by the residency manager and when scheduling `on_demand` loads. Estimates are rough; profile under your actual settings.
- **License** — distribution license of the checkpoint.
- **YAML snippet** — a copy-pasteable `component:` block that loads the model with sensible defaults.

The snippets omit the surrounding `controller:` / `workflow:` blocks — pair them with the controller/workflow shape from the task's example in [`examples/model-tasks/`](../../examples/model-tasks/).

> **How to read `demands`**: `demands: [{device: cuda, memory: 14GB}]` means the residency manager reserves 14 GB on a CUDA device before loading. Omit `demands` when the component always stays resident; add it when `on_demand: true` is used so the manager can plan evictions. Values below are starting points under bf16/fp16 loading — int8/int4 quantization usually halves or quarters them.

## Per-task files

### Text
- [chat-completion.md](chat-completion.md) — Conversational LLMs with tool calling.
- [text-generation.md](text-generation.md) — Prompt → text free-form generation.
- [text-to-text.md](text-to-text.md) — seq2seq (summarization, translation).
- [text-embedding.md](text-embedding.md) — Sentence/document vector encoders.
- [text-classification.md](text-classification.md) — Single/multi-label text classification.
- [text-reranking.md](text-reranking.md) — Cross-encoder reranking.
- [typed-decision.md](typed-decision.md) — Schema-constrained structured verdicts.
- [audio-text-alignment.md](audio-text-alignment.md) — Forced alignment (CTC).

### Image — generation & understanding
- [image-generation.md](image-generation.md) — Text → image and image editing.
- [image-text-to-text.md](image-text-to-text.md) — Vision-language models (VLM).
- [image-to-text.md](image-to-text.md) — Captioning and document OCR.
- [image-embedding.md](image-embedding.md) — Image vector encoders.
- [image-text-scoring.md](image-text-scoring.md) — Text ↔ image similarity scoring.
- [image-background-removal.md](image-background-removal.md) — Alpha matting / salient-object extraction.
- [image-segmentation.md](image-segmentation.md) — Mask prediction (SAM family).
- [depth-estimation.md](depth-estimation.md) — Monocular depth prediction.
- [image-edge-detection.md](image-edge-detection.md) — HED, PiDiNet, lineart (ControlNet conditioners).
- [image-deblurring.md](image-deblurring.md) — Blur restoration.
- [image-upscaling.md](image-upscaling.md) — Super-resolution.
- [image-to-3d.md](image-to-3d.md) — Image → 3D mesh / Gaussian splat.
- [model-3d-rigging.md](model-3d-rigging.md) — Existing 3D mesh → auto-generated skeleton + skin weights.

### Detection, tracking & biometrics
- [object-detection.md](object-detection.md) — YOLO-family detectors.
- [object-tracking.md](object-tracking.md) — Detect + track across frames.
- [face-detection.md](face-detection.md) — Face bounding boxes + landmarks.
- [face-embedding.md](face-embedding.md) — Face identity embeddings.
- [face-swap.md](face-swap.md) — Insert source face into target.
- [face-tracking.md](face-tracking.md) — Face detection + tracker.
- [face-emotion-classification.md](face-emotion-classification.md) — Emotion labels from face crops.
- [pose-detection.md](pose-detection.md) — Body keypoint estimation.
- [pose-tracking.md](pose-tracking.md) — Pose + tracker.
- [hand-detection.md](hand-detection.md) — Hand landmarks (MediaPipe).
- [active-speaker-detection.md](active-speaker-detection.md) — AV active-speaker scoring.
- [human-mesh-recovery.md](human-mesh-recovery.md) — Image/video → SMPL mesh.
- [face-mesh-recovery.md](face-mesh-recovery.md) — Image → GNM Head mesh + 729 dense facial landmarks.

### Audio & speech
- [speech-to-text.md](speech-to-text.md) — ASR (Whisper, Voxtral, etc.).
- [text-to-speech.md](text-to-speech.md) — TTS (Qwen, Chatterbox, Kokoro, etc.).
- [voice-activity-detection.md](voice-activity-detection.md) — Silero VAD.
- [voice-embedding.md](voice-embedding.md) — Speaker embeddings (pyannote).
- [speaker-diarization.md](speaker-diarization.md) — Who-spoke-when.
- [audio-source-separation.md](audio-source-separation.md) — General audio separation (SAM-Audio).

### Music
- [music-generation.md](music-generation.md) — ACE-Step, YuE2, MIDI-DDSP, MiniMax-Music3.
- [music-source-separation.md](music-source-separation.md) — Demucs, MDX-Net, Roformer.
- [music-transcription.md](music-transcription.md) — Audio → MIDI/notes.
- [music-beat-tracking.md](music-beat-tracking.md) — Beat and downbeat tracking.
- [music-embedding.md](music-embedding.md) — Sample-level audio embeddings.
- [music-performance.md](music-performance.md) — MIDI → expressive performance (VirtuosoNet).
- [music-pitch-estimation.md](music-pitch-estimation.md) — Self-supervised pitch (PESTO).

### Video
- [text-to-video.md](text-to-video.md) — T2V (MiniMax-H3, Wan 2.2, Pi-H3).
- [image-to-video.md](image-to-video.md) — I2V (Wan 2.2, MiniMax-H3).
- [video-to-video.md](video-to-video.md) — AnimateDiff, Wan-Animate, MiniMax-H3.
- [video-upscaling.md](video-upscaling.md) — Per-frame video super-resolution.
- [video-embedding.md](video-embedding.md) — X-CLIP, VideoMAE.
- [video-text-scoring.md](video-text-scoring.md) — Video ↔ text scoring.
- [shot-boundary-detection.md](shot-boundary-detection.md) — TransNetV2.
- [lip-sync.md](lip-sync.md) — Wav2Lip, MuseTalk, LatentSync.
- [talking-head.md](talking-head.md) — SadTalker, Hallo2/3, EchoMimic, FLOAT, Sonic.
- [motion-generation.md](motion-generation.md) — Kimodo motion synthesis.
