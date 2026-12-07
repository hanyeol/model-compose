# Image-Text-to-Text Example (Qwen3.6-27B)

This example runs Alibaba's Qwen3.6-27B locally as a vision-language model that answers text prompts grounded in an input image. Qwen3.6-27B is a mid-sized flagship VLM aimed at strong multimodal reasoning, document understanding, and grounded chat.

## Prerequisites

- model-compose installed and available in your PATH
- A GPU with **at least 48GB VRAM** (e.g. A6000, A100 40/80GB, H100) for fp16 inference; 8-bit / 4-bit quantization can drop this below 24GB
- System RAM: 64GB+ recommended
- Internet connection for the initial model download (~55GB of weights)

> The example uses `architecture: auto` because the DSL does not yet ship a dedicated `qwen3-vl` architecture; the HuggingFace driver resolves the correct processor and model classes from the repo's config.

## How to Run

1. Start the service:
   ```bash
   model-compose up
   ```

2. Run the workflow:

   **Using API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/image.jpg" \
     -F 'input={"image": "@image", "prompt": "Describe what is happening in this image."}'
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload an image and enter a prompt
   - Click "Run Workflow"

   **Using CLI:**
   ```bash
   model-compose run --input '{"image": "/path/to/your/image.jpg", "prompt": "Describe this image."}'
   ```

## Component Details

- **Model**: [Qwen/Qwen3.6-27B](https://huggingface.co/Qwen/Qwen3.6-27B)
- **Family**: Qwen3.6 vision-language transformer (dense, dynamic image resolution)
- **Parameters**: ~27B
- **Capabilities**: Open-ended VQA, image description, document / chart / UI understanding, grounded reasoning
- **License**: See the model card on HuggingFace
- **Action Defaults**: `max_output_length: 512`, `do_sample: false` (deterministic)

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `generated` | text | Model's response to the prompt, grounded in the image |

## Tips

- **Why 27B**: 27B is a sweet spot between the small (3B, 7B) and flagship (72B+) Qwen VLMs — it offers markedly better reasoning and OCR than the smaller variants while still being single-GPU-servable with modest quantization.
- **VRAM budget**:
  - fp16 bf16: ~55GB (needs A100 80GB / H100 or multi-GPU shard)
  - int8: ~28-30GB (fits on A6000 48GB or H100)
  - int4: ~16-18GB (fits on a 24GB consumer GPU)
- **Sampling for creative output**: Switch to `do_sample: true` with `temperature: 0.7`, `top_p: 0.9` for more varied descriptions.
- **Image resolution**: Dynamic resolution means larger inputs produce more visual tokens — expect proportionally higher latency and VRAM on high-resolution images.
- **Alternatives**:
  - `Qwen/Qwen2.5-VL-3B-Instruct` — small, fast
  - `Qwen/Qwen2.5-VL-7B-Instruct` — balanced
  - `Qwen/Qwen2.5-VL-72B-Instruct` — flagship (requires multi-GPU)

## Troubleshooting

- **Out of memory**: Enable 8-bit or 4-bit quantization, or switch to a smaller Qwen VL variant (`Qwen/Qwen2.5-VL-7B-Instruct`).
- **Slow inference**: CPU inference is impractical at 27B; use a CUDA GPU. Tensor parallelism across 2 GPUs helps on fp16.
- **Truncated answers**: Increase `max_output_length` (default 512).
- **Model download fails**: 55GB is a large download — verify free disk space and a stable connection; HuggingFace mirrors or `huggingface-cli download` can be helpful.
