# image-to-text

Image captioning and document understanding — models that take an image (optionally with a short conditioning prompt) and emit a caption, VQA answer, or structured text. Covers the captioner families (BLIP, BLIP-2, GIT, Pix2Struct, Kosmos-2), document-specialist Donut, and the ONNX-native RapidOCR / PaddleOCR family. Routed through `huggingface` (`AutoModelForVision2Seq`) or `custom` (RapidOCR).

### BLIP

Salesforce's original bootstrapped vision-language pretraining model — a ViT encoder + text decoder trained for captioning and VQA. Pick it as the smallest, fastest general-purpose captioner (fits comfortably on CPU-only or small GPUs).

- **Checkpoints**: `Salesforce/blip-image-captioning-large`
- **Format / Driver**: `safetensors` / `huggingface` (`blip`)
- **Devices**: CUDA (RTX 4090 class — 24 GB; also runs well on CPU).
- **Runtime**: `native`.
- **Demands (estimated)**: ~2 GB CUDA / ~2 GB RAM at fp32 (470M params).
- **License**: `bsd-3`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-to-text
    driver: huggingface
    architecture: blip
    model: Salesforce/blip-image-captioning-large
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      prompt: ${input.prompt as text}
  ```

### BLIP-2

Successor to BLIP — freezes a strong vision encoder and a large LLM decoder (OPT / Flan-T5) and connects them through a lightweight Q-Former. Pick BLIP-2 when you want BLIP-level captioning plus instruction-aware VQA without training a full VLM.

- **Checkpoints**: `Salesforce/blip2-opt-2.7b`, `Salesforce/blip2-opt-6.7b`, `Salesforce/blip2-flan-t5-xl`
- **Format / Driver**: `safetensors` / `huggingface` (`blip2`)
- **Devices**: CUDA (RTX 4090 class — 24 GB).
- **Runtime**: `native`.
- **Demands (estimated)**: ~7 GB for OPT-2.7B at bf16; ~16 GB for OPT-6.7B.
- **License**: `mit`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-to-text
    driver: huggingface
    architecture: blip2
    model: Salesforce/blip2-opt-2.7b
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      prompt: ${input.prompt as text}
  ```

### Donut

Naver Clova's OCR-free document-understanding transformer — a Swin encoder + BART decoder trained to emit structured text (JSON key-values, DocVQA answers) directly from a document image, with no separate OCR step. Pick it for receipt/invoice parsing and short DocVQA.

- **Checkpoints**: `naver-clova-ix/donut-base-finetuned-docvqa`, `naver-clova-ix/donut-base-finetuned-cord-v2`
- **Format / Driver**: `safetensors` / `huggingface` (`donut`)
- **Devices**: CUDA (RTX 4090 class — 24 GB; runs on CPU for low-throughput jobs).
- **Runtime**: `native`.
- **Demands (estimated)**: ~1 GB CUDA at fp32 (143M params).
- **License**: `mit`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-to-text
    driver: huggingface
    architecture: donut
    model: naver-clova-ix/donut-base-finetuned-docvqa
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      prompt: ${input.question as text}
  ```

### RapidOCR

The RapidAI / PaddleOCR ONNX distribution — classical two-stage OCR (text detection + text recognition) packaged as ONNX models with multilingual mobile/server variants. Pick it when you need fast, lightweight, CPU-friendly OCR with per-line polygons (and aren't trying to transcribe a full document into markdown — use a VLM for that).

- **Checkpoints / Presets**: `v6-small` (default), `v6-tiny`, `v6-medium`, `v5-mobile`, `v5-server`, `v4-mobile`, `v4-server`
  - Language subset: `v6-*` → en/zh; `v5-mobile` → en/zh/ko; `v4-mobile` → en/zh/ja/ko; `*-server` → zh-only.
- **Format / Driver**: `onnx` / `custom` (`rapidocr`)
- **Devices**: CPU or CUDA (RTX 4090 class). `*-server` presets are heavier and benefit from GPU; `*-mobile` presets run comfortably on CPU.
- **Runtime**: `native`.
- **Demands (estimated)**: Sub-GB — detection + recognition ONNX models combined stay under 500 MB on CPU/GPU.
- **License**: `apache-2.0`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-to-text
    driver: custom
    family: rapidocr
    preset: v6-small
    language: en
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      # Set `return_polygons: true` to get per-line [{x, y}, ...] polygons and scores alongside the text.
  ```

### GIT

Microsoft's Generative Image-to-text Transformer — a single transformer trained for caption / VQA generation. Pick it when you want a BLIP-style captioner with slightly different priors; the COCO fine-tunes are strong captioners.

- **Checkpoints**: `microsoft/git-base-coco`, `microsoft/git-large-coco`, `microsoft/git-base-vqav2`
- **Format / Driver**: `safetensors` / `huggingface` (`git`)
- **Devices**: CUDA (RTX 4090 class — 24 GB; also runs on CPU).
- **Runtime**: `native`.
- **Demands (estimated)**: ~1 GB for base; ~2 GB for large at fp32.
- **License**: `mit`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-to-text
    driver: huggingface
    architecture: git
    model: microsoft/git-base-coco
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      prompt: ${input.prompt as text}
  ```

### Pix2Struct

Google's screenshot-pretrained image-to-text model — the vision encoder takes a rendered screenshot/chart/UI and the decoder emits structured text. Pick it for chart QA, UI parsing, or document understanding when the input is a screen-like image rather than a photo.

- **Checkpoints**: `google/pix2struct-base`, `google/pix2struct-docvqa-base`, `google/pix2struct-ai2d-base`
- **Format / Driver**: `safetensors` / `huggingface` (`pix2struct`)
- **Devices**: CUDA (RTX 4090 class — 24 GB; runs on CPU).
- **Runtime**: `native`.
- **Demands (estimated)**: ~2 GB CUDA at fp32 (282M params).
- **License**: `apache-2.0`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-to-text
    driver: huggingface
    architecture: pix2struct
    model: google/pix2struct-base
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      prompt: ${input.prompt as text}
  ```

### Kosmos-2

Microsoft's grounded VLM — emits captions with inline `<bbox>` tags pointing back at image regions, so each noun phrase is tied to a bounding box. Pick it for grounded captioning and referring-expression generation.

- **Checkpoints**: `microsoft/kosmos-2-patch14-224`
- **Format / Driver**: `safetensors` / `huggingface` (`kosmos2`)
- **Devices**: CUDA (RTX 4090 class — 24 GB).
- **Runtime**: `native`.
- **Demands (estimated)**: ~4 GB CUDA at bf16 (1.6B params).
- **License**: `mit`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-to-text
    driver: huggingface
    architecture: kosmos2
    model: microsoft/kosmos-2-patch14-224
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      # Common grounding prompt: `<grounding>An image of` — leave empty for a plain caption.
      prompt: ${input.prompt as text}
  ```
