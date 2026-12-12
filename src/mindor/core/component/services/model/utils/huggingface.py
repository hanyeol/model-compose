from typing import List
import os, json

def get_quantization_methods(model_path: str) -> List[str]:
    """Return the pre-quantization methods declared by a HuggingFace checkpoint
    at ``model_path`` — ``bitsandbytes``, ``gptq``, ``awq``,
    ``compressed-tensors``, etc. Covers flat transformers repos and diffusers
    pipelines; a pipeline can mix backends per submodule, so the result is a
    deduplicated list in submodule-scan order. Empty for unquantized or
    non-HF layouts.

    transformers/diffusers write a ``quantization_config`` block into
    ``config.json`` when a checkpoint is saved pre-quantized; ``from_pretrained``
    reads it back to pick the right loader.
    """
    config_paths = [ os.path.join(model_path, "config.json") ]

    # Diffusion pipelines keep `quantization_config` inside each submodule's
    # own `config.json`; the pipeline root only has `model_index.json`.
    if os.path.isfile(os.path.join(model_path, "model_index.json")):
        for entry in sorted(os.listdir(model_path)):
            module_dir = os.path.join(model_path, entry)

            if not os.path.isdir(module_dir):
                continue

            config_paths.append(os.path.join(module_dir, "config.json"))

    methods: List[str] = []

    for config_path in config_paths:
        try:
            with open(config_path) as f:
                config = json.load(f)
        except (OSError, json.JSONDecodeError):
            continue

        quantization_config = config.get("quantization_config")

        if not isinstance(quantization_config, dict):
            continue

        method = quantization_config.get("quant_method")

        if method is not None and method not in methods:
            methods.append(method)

    return methods
