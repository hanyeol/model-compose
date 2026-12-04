from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Type, Literal, Optional, Dict, List, Set, Annotated, Callable, Any
from pydantic import BaseModel
from mindor.dsl.schema.component import ModelComponentConfig, ModelConfig, HuggingfaceModelConfig, ModelQuantizationType
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.component.impl.model.tasks.base.vllm import VllmEngineOptionsConfig
from mindor.core.foundation.package.cuda import is_cuda_installed
from mindor.core.logger import logging
from .common import ModelTaskDriver

if TYPE_CHECKING:
    from vllm import AsyncLLMEngine, AsyncEngineArgs
    from transformers.tokenization_utils_base import PreTrainedTokenizerBase

_BITSANDBYTES_QUANT_TYPES = {
    ModelQuantizationType.INT8,
    ModelQuantizationType.INT4,
    ModelQuantizationType.FP4,
    ModelQuantizationType.NF4,
}

class VllmModelTaskDriver(ModelTaskDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.engine: Optional[AsyncLLMEngine] = None
        self.engine_args: Optional[AsyncEngineArgs] = None
        self.tokenizer: Optional[PreTrainedTokenizerBase] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        requirements: List[Union[str, Tuple[str, List[str]]]] = [ "vllm>=0.11.0,<0.34.0" ]

        # Unlocks FlashInfer kernels (CUTLASS MoE, TRTLLM, CuTe DSL) that vLLM
        # leaves as optional deps. flashinfer-cubin ships pre-built CUDA
        # binaries so no nvcc is needed at runtime; nvidia-cutlass-dsl enables
        # the Python-side CuTe DSL path. Both are CUDA-only.
        if is_cuda_installed():
            requirements.extend([
                "nvidia-cutlass-dsl",
                "flashinfer-cubin"
            ])

        return requirements

    async def _load_model(self) -> None:
        model_path = await self._provision_model(self.config.model)

        logging.info(f"Component '{self.id}': loading vLLM model from '{model_path}'")

        def _load() -> Tuple[AsyncLLMEngine, AsyncEngineArgs]:
            from vllm import AsyncEngineArgs, AsyncLLMEngine
            from transformers import AutoTokenizer

            params: Dict[str, Any] = {
                **self._get_model_params(self.config.model),
                **self._get_model_options(self.config),
            }

            engine_args = AsyncEngineArgs(model=model_path, **params)
            engine = AsyncLLMEngine.from_engine_args(engine_args)

            self._load_tokenizer(AutoTokenizer, model_path, params)

            return engine, engine_args

        self.engine, self.engine_args = await self._run_in_executor(_load)

    def _load_tokenizer(self, tokenizer_class: Type[PreTrainedTokenizerBase], model_path: str, params: Dict[str, Any]) -> None:
        tokenizer_path = params.get("tokenizer") or model_path
        tokenizer_params: Dict[str, Any] = {}

        if params.get("trust_remote_code"):
            tokenizer_params["trust_remote_code"] = True

        if params.get("tokenizer_revision"):
            tokenizer_params["revision"] = params["tokenizer_revision"]
        elif params.get("revision"):
            tokenizer_params["revision"] = params["revision"]

        self.tokenizer = tokenizer_class.from_pretrained(tokenizer_path, **tokenizer_params)

    async def _unload_model(self) -> None:
        if self.engine is not None:
            try:
                shutdown = getattr(self.engine, "shutdown_background_loop", None)

                if callable(shutdown):
                    shutdown()
            except Exception:
                pass

            self.engine = None

        self.engine_args = None
        self.tokenizer = None

        try:
            import gc

            gc.collect()
        except Exception:
            pass

        try:
            import torch

            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        except Exception:
            pass

    def _get_model_params(self, model: ModelConfig) -> Dict[str, Any]:
        params: Dict[str, Any] = {}

        if isinstance(model, HuggingfaceModelConfig):
            if model.revision is not None:
                params["revision"] = model.revision

            if model.cache_dir is not None:
                params["download_dir"] = model.cache_dir

            if model.token is not None:
                params["hf_token"] = model.token

            if model.trust_remote_code is not None:
                params["trust_remote_code"] = model.trust_remote_code

        return params

    def _get_model_options(self, config: BaseModel) -> Dict[str, Any]:
        options: Dict[str, Any] = {}

        precision = getattr(config, "precision", None)

        if precision is not None:
            options["dtype"] = precision.value

        quantization = getattr(config, "quantization", None)

        if quantization is not None and quantization.type in _BITSANDBYTES_QUANT_TYPES:
            options["quantization"] = "bitsandbytes"

        engine_options = getattr(config, "options", None)

        if isinstance(engine_options, VllmEngineOptionsConfig):
            for field, value in engine_options.model_dump(exclude_none=True).items():
                options[field] = value

        return options
