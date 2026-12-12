from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Type, Optional, Dict, List, Any
from mindor.dsl.schema.component import (
    ModelComponentConfig,
    CommonModelComponentConfig,
    PeftAdapterConfig,
    ModelSubmoduleConfig,
    ModelConfig,
    HuggingfaceModelConfig,
    ModelPrecision,
    ModelQuantizationConfig,
    ModelQuantizationType,
    DeviceMode,
)
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import AppliedPeftAdapterConfig
from mindor.core.foundation.package.torch import torch_requirements
from ..common import ModelTaskDriver
from ...utils.huggingface import get_quantization_methods
import asyncio, os

if TYPE_CHECKING:
    from transformers import PreTrainedModel
    import torch

class HuggingfaceModelTaskDriver(ModelTaskDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

    def _get_setup_requirements(self) -> List[Union[str, Tuple[str, List[str]]]]:
        requirements = [
            *self._get_torch_requirements(),
            *self._get_transformers_requirements(),
            *self._get_huggingface_hub_requirements(),
            "accelerate",
        ]

        if self.config.quantization:
            requirements.extend(self._get_bitsandbytes_requirements())

        if self.config.peft_adapter:
            requirements.extend(self._get_peft_requirements())

        return requirements

    def _get_quantization_requirements(self, methods: List[str]) -> List[str]:
        requirements: List[str] = []

        for method in methods:
            for spec in self._get_quantization_requirement(method):
                if spec not in requirements:
                    requirements.append(spec)

        return requirements

    def _get_quantization_requirement(self, method: str) -> List[str]:
        if method == "bitsandbytes":
            return self._get_bitsandbytes_requirements()

        if method == "gptq":
            return [ "gptqmodel>=2.0.0", "optimum>=1.24.0" ]

        if method == "awq":
            return [ "autoawq>=0.2.0" ]

        if method == "hqq":
            return [ "hqq>=0.2.0" ]

        if method == "compressed-tensors":
            return [ "compressed-tensors" ]

        if method == "torchao":
            return [ "torchao" ]

        if method == "quanto":
            return [ "optimum-quanto" ]

        return []

    def _get_torch_requirements(self) -> List[str]:
        return torch_requirements("torch")

    def _get_transformers_requirements(self) -> List[str]:
        return [ "transformers>=4.52.0" ]

    def _get_huggingface_hub_requirements(self) -> List[str]:
        return [ "huggingface_hub!=1.33.0,<3.0" ]

    def _get_bitsandbytes_requirements(self) -> List[str]:
        return [ "bitsandbytes>=0.50.0" ]

    def _get_peft_requirements(self) -> List[str]:
        return [ "peft" ]

    async def _load_pretrained_model(self) -> Tuple[PreTrainedModel, str]:
        model_path = await self._provision_model(self.config.model)
        quantization_methods = get_quantization_methods(model_path)

        # A pre-quantized checkpoint only reveals its backend in `config.json`
        # after download, so install the matching package lazily — otherwise
        # `from_pretrained` fails importing the quantizer.
        if quantization_methods:
            await self._install_packages(self._get_quantization_requirements(quantization_methods))

        device = self._resolve_device(self.config.device) if self.config.device_mode == DeviceMode.SINGLE else None
        dtype = self._get_model_dtype()

        model_class = self._get_model_class()
        quantization_config = self._resolve_quantization_config(self.config, device, dtype)
        is_prequantized = bool(quantization_methods)

        def _load() -> PreTrainedModel:
            params: Dict[str, Any] = {
                **self._get_model_params(self.config.model),
                **self._get_model_options(self.config)
            }

            if quantization_config is not None:
                params["quantization_config"] = quantization_config

            if device is not None:
                # Both runtime-quantized and pre-quantized bnb models must be
                # placed via device_map at load time; Linear4bit rejects a
                # follow-up `.to(device)`.
                if quantization_config is not None or is_prequantized:
                    params["device_map"] = { "": device }
            else:
                params["device_map"] = self.config.device_mode.value

            return model_class.from_pretrained(model_path, **params)

        model = await self._run_in_executor(_load)

        if len(self.config.peft_adapter or []) > 0:
            model = await self._load_peft_adapters(model, self.config.peft_adapter)

        if device is not None and quantization_config is None and not is_prequantized:
            model = await self._run_in_executor(model.to, device)

        return model, model_path

    async def _load_peft_adapters(
        self,
        base_model: PreTrainedModel,
        adapters: List[PeftAdapterConfig]
    ) -> PreTrainedModel:
        from peft import PeftModel

        peft_model_paths = await asyncio.gather(*[
            self._provision_model(adapter.model) for adapter in adapters
        ])

        def _load() -> PreTrainedModel:
            peft_model = PeftModel.from_pretrained(
                base_model,
                peft_model_paths[0],
                adapter_name=adapters[0].name,
                **self._get_model_params(adapters[0].model),
                **self._get_model_options(adapters[0]),
            )

            for index in range(1, len(adapters)):
                peft_model.load_adapter(
                    peft_model_paths[index],
                    adapter_name=adapters[index].name,
                    **self._get_model_params(adapters[index].model),
                    **self._get_model_options(adapters[index]),
                )

            # Leave the adapter layers off by default; actions turn them on per request.
            if hasattr(peft_model, "disable_adapter_layers"):
                peft_model.disable_adapter_layers()

            return peft_model

        return await self._run_in_executor(_load)

    def _apply_peft_adapters(self, adapters: List[AppliedPeftAdapterConfig]) -> None:
        # peft forward blends every active adapter as `base(x) + sum(scale_i * B_i @ A_i @ x)`,
        # so activating multiple names + per-adapter scale avoids a one-shot merge.
        from peft.tuners.tuners_utils import BaseTunerLayer

        names = [ adapter.name for adapter in adapters ]
        weights = [ float(adapter.weight) for adapter in adapters ]

        if hasattr(self.model, "enable_adapter_layers"):
            self.model.enable_adapter_layers()

        for module in self.model.modules():
            if not isinstance(module, BaseTunerLayer):
                continue

            module.set_adapter(names)

            for name, weight in zip(names, weights):
                module.set_scale(name, weight)

    def _disable_peft_adapters(self) -> None:
        if hasattr(self.model, "disable_adapter_layers"):
            self.model.disable_adapter_layers()

    def _get_model_params(self, model: ModelConfig) -> Dict[str, Any]:
        params: Dict[str, Any] = {}

        if isinstance(model, HuggingfaceModelConfig):
            if model.revision:
                params["revision"] = model.revision

            if model.cache_dir:
                params["cache_dir"] = model.cache_dir

            if model.local_files_only:
                params["local_files_only"] = True

            token = model.token or os.environ.get("HF_TOKEN")

            if token:
                params["token"] = token

            if model.trust_remote_code is not None:
                params["trust_remote_code"] = model.trust_remote_code

        return params

    def _get_model_options(
        self,
        config: Union[CommonModelComponentConfig, ModelSubmoduleConfig],
        default_dtype: Optional[torch.dtype] = None
    ) -> Dict[str, Any]:
        options: Dict[str, Any] = {}

        if default_dtype is not None:
            options["torch_dtype"] = default_dtype

        if config.precision is None:
            if isinstance(config, CommonModelComponentConfig) and "torch_dtype" not in options:
                # Match the checkpoint's native dtype when loading the base model;
                # without this transformers silently upcasts to float32 and doubles
                # the memory footprint. PEFT adapter / VAE sub-configs skip this —
                # they're layered onto an already-loaded base model.
                options["torch_dtype"] = "auto"
        else:
            options["torch_dtype"] = self._resolve_torch_dtype(config.precision)

        if config.low_cpu_mem_usage:
            options["low_cpu_mem_usage"] = True

        return options

    def _resolve_quantization_config(
        self,
        config: CommonModelComponentConfig,
        device: Optional[torch.device],
        default_dtype: Optional[torch.dtype] = None
    ) -> Optional[Any]:
        quantization: Optional[ModelQuantizationConfig] = config.quantization

        if quantization is None:
            return None

        # bitsandbytes only ships CUDA and MPS kernels (MPS since 0.50.0, torch >= 2.9).
        # `device is None` means device_mode != SINGLE, so accelerate places shards itself.
        if device is not None and device.type not in ("cuda", "mps"):
            raise ValueError(
                f"quantization requires a CUDA or MPS device; got device={device}. "
                "Set device to 'cuda' / 'mps' or remove the `quantization` field."
            )

        from transformers import BitsAndBytesConfig
        import torch

        if quantization.type == ModelQuantizationType.INT8:
            return BitsAndBytesConfig(load_in_8bit=True)

        # int4/fp4/nf4 all take the 4-bit path; `quant_type` selects the block format.
        if quantization.type in (ModelQuantizationType.INT4, ModelQuantizationType.NF4):
            quant_type = "nf4"
        else:
            quant_type = "fp4"

        if quantization.compute_dtype is not None:
            compute_dtype = getattr(torch, quantization.compute_dtype)
        else:
            compute_dtype = default_dtype

        return BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type=quant_type,
            bnb_4bit_compute_dtype=compute_dtype,
            bnb_4bit_use_double_quant=quantization.double_quant,
        )

    def _get_model_class(self) -> Type[PreTrainedModel]:
        raise NotImplementedError("Model class loader not implemented.")

    def _get_model_dtype(self) -> Optional[torch.dtype]:
        if self.config.precision is not None:
            return self._resolve_torch_dtype(self.config.precision)

        return None

    def _get_model_device(self, model: PreTrainedModel) -> torch.device:
        return next(model.parameters()).device
