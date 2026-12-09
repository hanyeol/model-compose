from typing import Optional, List
from pydantic import BaseModel, Field

class LlamaCppEngineOptionsConfig(BaseModel):
    n_gpu_layers: Optional[int] = Field(default=None, description="Number of model layers offloaded to GPU; -1 offloads all layers.")
    n_ctx: Optional[int] = Field(default=None, description="Context window size in tokens.")
    n_batch: Optional[int] = Field(default=None, description="Batch size used for prompt processing.")
    n_seq_max: Optional[int] = Field(default=None, description="Maximum number of parallel sequences per decode batch; bump above 1 to batch multiple prompts or return sequences.")
    n_threads: Optional[int] = Field(default=None, description="Number of CPU threads used for inference.")
    flash_attn: Optional[bool] = Field(default=None, description="Enable flash attention to shrink the compute buffer at long context.")
    type_k: Optional[int] = Field(default=None, description="GGML type used for the K cache (e.g. quantized KV cache).")
    type_v: Optional[int] = Field(default=None, description="GGML type used for the V cache (e.g. quantized KV cache).")
    split_mode: Optional[int] = Field(default=None, description="How the model is split across multiple GPUs.")
    tensor_split: Optional[List[float]] = Field(default=None, description="Per-GPU fractions used when splitting the model across devices.")
    offload_kqv: Optional[bool] = Field(default=None, description="Offload the KQV compute buffer to GPU.")
    use_mmap: Optional[bool] = Field(default=None, description="Memory-map the model file instead of loading it fully into RAM.")
    use_mlock: Optional[bool] = Field(default=None, description="Lock the model in memory to prevent swapping.")
    verbose: bool = Field(default=False, description="Whether to emit verbose logging from llama.cpp.")
