# GUI Agent Example (UI-TARS 1.5 7B)

This example runs ByteDance's `ByteDance-Seed/UI-TARS-1.5-7B`, a vision-language model purpose-built for GUI automation and agentic computer-use tasks. It takes a screenshot plus a natural-language instruction and returns the next action the agent proposes. It runs locally through model-compose's built-in image-text-to-text task.

## Prerequisites

- model-compose installed and available in your PATH
- A GPU with ~16GB+ VRAM is recommended for a 7B VLM; smaller cards work with quantization enabled
- Internet connection for the initial model download

### Architecture Setting

The HuggingFace architecture enum in model-compose does not have a dedicated entry for UI-TARS, so `architecture: auto` is used. The driver routes the repository through `AutoModelForImageTextToText`, which selects the processor and model classes declared in the repository's config.

### Use Case: GUI Automation

UI-TARS is trained to interpret GUI screenshots (desktop, mobile, and web) and output grounded actions — clicks, typing, scrolling, drag operations, and higher-level navigation. It is the building block for agent loops that drive real applications:

1. Capture a screenshot from the target environment
2. Send the screenshot plus the user's goal as the prompt
3. Parse the model's action proposal and execute it in the environment
4. Capture the next screenshot and iterate

This example focuses on step 2 — single-shot inference. Wrapping it in an outer control loop (automation tool, RPA framework, or browser driver) is left to the integrator.

## How to Run

1. Start the service:
   ```bash
   model-compose up
   ```

2. Run the workflow:

   **Using API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/screenshot.png" \
     -F "input[prompt]=The user wants to compose a new email. What is the next action?"
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload a GUI screenshot and enter a goal-oriented `prompt`
   - Click "Run Workflow"

   **Using CLI:**
   ```bash
   model-compose run --input '{"image": "/path/to/screenshot.png", "prompt": "Click the Send button."}'
   ```

## Component Details

- **Model**: [ByteDance-Seed/UI-TARS-1.5-7B](https://huggingface.co/ByteDance-Seed/UI-TARS-1.5-7B)
- **Developer**: ByteDance Seed
- **Approximate Parameters**: ~8 billion (7B class)
- **Architecture**: `auto` (routes through `AutoModelForImageTextToText`)
- **Specialization**: GUI understanding and action generation across desktop, web, and mobile UIs
- **License**: Refer to the model card on HuggingFace

### Input Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `image` | image | Yes | GUI screenshot (PNG recommended; JPEG also works) |
| `prompt` | text | Yes | Agent instruction, user goal, or question about the screen |

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `generated` | text | Model's proposed action, grounded answer, or screen description |

## Tips

- **Screenshot quality**: Use native-resolution captures; downscaling very high-DPI screens can hide small UI targets.
- **Action schema**: UI-TARS outputs textual action descriptions; downstream code can regex-parse coordinates or action names. Spell out the expected format in the prompt if you need strict structure.
- **Deterministic answers**: `do_sample: false` is strongly recommended in agent loops — agents need reproducible decisions.
- **Loop integration**: Pair this component with a screenshot-capture job and an action-execution job (e.g. via `pyautogui`, Playwright, or an Android MCP server) to close the loop.

## Troubleshooting

- **Out of memory**: Enable 4-bit or 8-bit quantization on the component, or drop to a smaller sibling checkpoint if available.
- **Slow first request**: 7B weights take a bit to download and load on first startup; subsequent runs reuse the cache.
- **Vague or wrong actions**: Make the prompt more specific — state the user's goal and the current screen's context explicitly.
- **Truncated output**: Increase `max_output_length` (default is 512 here).
