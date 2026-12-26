from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Type, Generic, TypeVar, Optional, Dict, List, Any
from mindor.dsl.schema.component import (
    ModelComponentConfig,
    ModelPrecision,
    ModelQuantizationConfig,
    ModelQuantizationType,
    DiffusionSubmodule,
    DiffusionCpuOffload,
    DiffusionSchedulerConfig,
    DiffusionSchedulerType,
    PeftAdapterConfig,
    PeftAdapterType,
    HuggingfaceModelConfig,
)
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import AppliedPeftAdapterConfig
from mindor.core.logger import logging
from .base import HuggingfaceModelTaskDriver
from ...utils.huggingface import get_quantization_methods

# ComfyUI/A1111 scheduler aliases mapped to a diffusers class and the kwargs
# that distinguish the variant. Extra per-call `options` (e.g. `beta_schedule`,
# `timestep_spacing`) are merged on top before `SchedulerClass.from_config`.
_SCHEDULER_ALIASES: Dict[DiffusionSchedulerType, Tuple[str, Dict[str, Any]]] = {
    DiffusionSchedulerType.DDIM:                ("DDIMScheduler",                    {}),
    DiffusionSchedulerType.DDPM:                ("DDPMScheduler",                    {}),
    DiffusionSchedulerType.EULER:               ("EulerDiscreteScheduler",           {}),
    DiffusionSchedulerType.EULER_KARRAS:        ("EulerDiscreteScheduler",           { "use_karras_sigmas": True }),
    DiffusionSchedulerType.EULER_A:             ("EulerAncestralDiscreteScheduler",  {}),
    DiffusionSchedulerType.HEUN:                ("HeunDiscreteScheduler",            {}),
    DiffusionSchedulerType.LMS:                 ("LMSDiscreteScheduler",             {}),
    DiffusionSchedulerType.LMS_KARRAS:          ("LMSDiscreteScheduler",             { "use_karras_sigmas": True }),
    DiffusionSchedulerType.DPM_2:               ("KDPM2DiscreteScheduler",           {}),
    DiffusionSchedulerType.DPM_2_KARRAS:        ("KDPM2DiscreteScheduler",           { "use_karras_sigmas": True }),
    DiffusionSchedulerType.DPM_2_A:             ("KDPM2AncestralDiscreteScheduler",  {}),
    DiffusionSchedulerType.DPM_2_A_KARRAS:      ("KDPM2AncestralDiscreteScheduler",  { "use_karras_sigmas": True }),
    DiffusionSchedulerType.DPMPP_2M:            ("DPMSolverMultistepScheduler",      {}),
    DiffusionSchedulerType.DPMPP_2M_KARRAS:     ("DPMSolverMultistepScheduler",      { "use_karras_sigmas": True }),
    DiffusionSchedulerType.DPMPP_2M_SDE:        ("DPMSolverMultistepScheduler",      { "algorithm_type": "sde-dpmsolver++" }),
    DiffusionSchedulerType.DPMPP_2M_SDE_KARRAS: ("DPMSolverMultistepScheduler",      { "algorithm_type": "sde-dpmsolver++", "use_karras_sigmas": True }),
    DiffusionSchedulerType.DPMPP_SDE:           ("DPMSolverSinglestepScheduler",     {}),
    DiffusionSchedulerType.DPMPP_SDE_KARRAS:    ("DPMSolverSinglestepScheduler",     { "use_karras_sigmas": True }),
    DiffusionSchedulerType.UNIPC:               ("UniPCMultistepScheduler",          {}),
    DiffusionSchedulerType.PNDM:                ("PNDMScheduler",                    {}),
    DiffusionSchedulerType.DEIS:                ("DEISMultistepScheduler",           {}),
    DiffusionSchedulerType.LCM:                 ("LCMScheduler",                     {}),
}

if TYPE_CHECKING:
    from diffusers import DiffusionPipeline
    import torch

TMethod = TypeVar("TMethod")

class HuggingfaceDiffusionPipelineTaskDriver(HuggingfaceModelTaskDriver, Generic[TMethod]):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.pipelines: Optional[Dict[Optional[TMethod], DiffusionPipeline]] = None
        self.device: Optional[torch.device] = None

    def _get_setup_requirements(self) -> List[Union[str, Tuple[str, List[str]]]]:
        return [
            *(super()._get_setup_requirements() or []),
            *self._get_diffusers_requirements(),
        ]

    def _get_diffusers_requirements(self) -> List[str]:
        return [ "diffusers" ]

    async def _load_model(self) -> None:
        methods = list({ getattr(action, "method", None) for action in self.config.actions })
        self.pipelines, self.device = await self._load_pretrained_pipelines(methods)

    async def _unload_model(self) -> None:
        self.pipelines = None
        self.device = None

    async def _load_pretrained_pipelines(self, methods: List[Optional[TMethod]]) -> Tuple[Dict[Optional[TMethod], DiffusionPipeline], torch.device]:
        model_path = await self._provision_model(self.config.model)
        quantization_methods = get_quantization_methods(model_path)

        # A pre-quantized checkpoint only reveals its backend in `config.json`
        # after download, so install the matching package lazily — otherwise
        # `DiffusionPipeline.from_pretrained` fails importing the quantizer.
        if quantization_methods:
            await self._install_packages(self._get_quantization_requirements(quantization_methods))

        device = self._resolve_device(self.config.device)
        dtype = self._get_pipeline_dtype(device)

        base_pipeline_class = self._get_pipeline_class(None)
        method_pipeline_classes = { method: self._get_pipeline_class(method) for method in methods }
        quantization_config = self._resolve_pipeline_quantization_config(device, dtype)

        submodules = await self._load_pipeline_submodules(device, dtype)

        peft_adapters = self.config.peft_adapter or []
        peft_adapter_paths = [ await self._provision_model(adapter.model) for adapter in peft_adapters ]

        cpu_offload = self._get_cpu_offload()
        vae_tiling  = self._get_vae_tiling()
        scheduler   = self._get_scheduler()

        def _load() -> Dict[Optional[TMethod], DiffusionPipeline]:
            params: Dict[str, Any] = {
                **self._get_model_params(self.config.model),
                **submodules,
                "torch_dtype": dtype,
            }

            if quantization_config is not None:
                params["quantization_config"] = quantization_config

            logging.info(f"Component '{self.id}': loading {base_pipeline_class.__name__} from {model_path}")

            # Pipeline-level `.to(device)` is safe even for quantized pipelines
            # (diffusers docs), unlike transformers' Linear4bit which rejects it.
            base_pipeline = base_pipeline_class.from_pretrained(model_path, **params)

            if isinstance(cpu_offload, list) and device.type == "cuda":
                self._move_modules_to_device(base_pipeline, device, cpu_offload)
            elif cpu_offload not in ("model", "sequential") or device.type != "cuda":
                base_pipeline = base_pipeline.to(device)

            if scheduler is not None:
                self._apply_scheduler(base_pipeline, scheduler)

            if peft_adapters:
                self._attach_peft_adapters(base_pipeline, peft_adapters, peft_adapter_paths)

            self._configure_memory(base_pipeline, device, cpu_offload, vae_tiling)

            pipelines: Dict[Optional[TMethod], DiffusionPipeline] = {}

            for method, pipeline_class in method_pipeline_classes.items():
                if pipeline_class is base_pipeline_class:
                    pipelines[method] = base_pipeline
                else:
                    logging.info(f"Component '{self.id}': deriving {pipeline_class.__name__} from {base_pipeline_class.__name__}")
                    derived_pipeline = pipeline_class.from_pipe(base_pipeline)
                    self._configure_memory(derived_pipeline, device, cpu_offload, vae_tiling)
                    pipelines[method] = derived_pipeline

            return pipelines

        pipelines = await self._run_in_executor(_load)

        return pipelines, device

    async def _load_pipeline_submodules(self, device: torch.device, dtype: torch.dtype) -> Dict[str, Any]:
        return {}

    def _attach_peft_adapters(
        self,
        pipeline: DiffusionPipeline,
        adapters: List[PeftAdapterConfig],
        adapter_paths: List[str],
    ) -> None:
        if not hasattr(pipeline, "load_lora_weights"):
            raise ValueError(
                f"{type(pipeline).__name__} does not support LoRA loading; remove `peft_adapter` from the component config."
            )

        for adapter, path in zip(adapters, adapter_paths):
            if adapter.type != PeftAdapterType.LORA:
                raise ValueError(
                    f"Diffusion pipelines only support PEFT adapter type 'lora'; got '{adapter.type.value}'."
                )

            load_params: Dict[str, Any] = { "adapter_name": adapter.name }

            if isinstance(adapter.model, HuggingfaceModelConfig) and adapter.model.filename:
                load_params["weight_name"] = adapter.model.filename

            logging.info(f"Component '{self.id}': loading LoRA adapter '{adapter.name}' from {path}")

            pipeline.load_lora_weights(path, **load_params)

        # Leave the adapters disabled by default; actions turn them on per request.
        if hasattr(pipeline, "disable_lora"):
            pipeline.disable_lora()

    def _apply_peft_adapters(self, adapters: List[AppliedPeftAdapterConfig]) -> None:
        names = [ adapter.name for adapter in adapters ]
        weights = [ float(adapter.weight) for adapter in adapters ]

        for pipeline in self.pipelines.values():
            if hasattr(pipeline, "enable_lora"):
                pipeline.enable_lora()

            if hasattr(pipeline, "set_adapters"):
                pipeline.set_adapters(names, adapter_weights=weights)

    def _disable_peft_adapters(self) -> None:
        for pipeline in self.pipelines.values():
            if hasattr(pipeline, "disable_lora"):
                pipeline.disable_lora()

    def _configure_memory(
        self,
        pipeline: DiffusionPipeline,
        device: torch.device,
        cpu_offload: Optional[DiffusionCpuOffload],
        vae_tiling: bool,
    ) -> None:
        if device.type == "cuda":
            if isinstance(cpu_offload, list):
                self._offload_modules_to_cpu(pipeline, device, cpu_offload)
            elif cpu_offload == "model":
                pipeline.enable_model_cpu_offload(device=device)
            elif cpu_offload == "sequential":
                pipeline.enable_sequential_cpu_offload(device=device)
        else:
            if cpu_offload is not None:
                logging.warning(f"Component '{self.id}': cpu_offload requires CUDA (device={device}); ignoring.")

        # VAE slicing is free. Tiling saves VRAM but can leave visible seams
        # at tile boundaries, so it is configurable.
        vae = getattr(pipeline, "vae", None)

        if vae is not None:
            if vae_tiling and hasattr(vae, "enable_tiling"):
                vae.enable_tiling()

            if hasattr(vae, "enable_slicing"):
                vae.enable_slicing()

    def _move_modules_to_device(
        self,
        pipeline: DiffusionPipeline,
        device: torch.device,
        submodules_to_offload: List[DiffusionSubmodule],
    ) -> None:
        import torch

        offload_names = { submodule.value if hasattr(submodule, "value") else submodule for submodule in submodules_to_offload }

        for name, module in pipeline.components.items():
            if name not in offload_names and isinstance(module, torch.nn.Module):
                module.to(device)

    def _offload_modules_to_cpu(
        self,
        pipeline: DiffusionPipeline,
        device: torch.device,
        submodules_to_offload: List[DiffusionSubmodule],
    ) -> None:
        from accelerate import cpu_offload as offload_to_cpu

        for submodule in submodules_to_offload:
            name = submodule.value if hasattr(submodule, "value") else submodule
            module = getattr(pipeline, name, None)

            if module is None:
                raise ValueError(f"cpu_offload: submodule '{name}' not present in pipeline.")

            offload_to_cpu(module, execution_device=device)

    def _resolve_pipeline_quantization_config(self, device: torch.device, default_dtype: torch.dtype) -> Optional[Any]:
        import torch

        quantization: Optional[ModelQuantizationConfig] = self.config.quantization

        if quantization is None:
            return None

        # bitsandbytes only ships CUDA and MPS kernels (MPS since 0.50.0, torch >= 2.9).
        # VAE/CLIP text encoders aren't quantized per diffusers docs, so components excludes them.
        if device.type not in ("cuda", "mps"):
            raise ValueError(
                f"quantization requires a CUDA or MPS device; got device={device}. "
                "Set device to 'cuda' / 'mps' or remove the `quantization` field."
            )

        components = self._get_quantizable_components()

        if not components:
            raise ValueError(
                f"quantization is set but this pipeline reports no quantizable components. "
                "Either implement `_get_quantizable_components` in the subclass or remove `quantization`."
            )

        from diffusers.quantizers import PipelineQuantizationConfig

        if quantization.type == ModelQuantizationType.INT8:
            return PipelineQuantizationConfig(
                quant_backend="bitsandbytes_8bit",
                quant_kwargs={ "load_in_8bit": True },
                components_to_quantize=components,
            )

        # int4/fp4/nf4 all take the 4-bit path; `quant_type` selects the block format.
        if quantization.type in (ModelQuantizationType.INT4, ModelQuantizationType.NF4):
            quant_type = "nf4"
        else:
            quant_type = "fp4"

        if quantization.compute_dtype is not None:
            compute_dtype = getattr(torch, quantization.compute_dtype)
        else:
            compute_dtype = default_dtype

        return PipelineQuantizationConfig(
            quant_backend="bitsandbytes_4bit",
            quant_kwargs={
                "load_in_4bit": True,
                "bnb_4bit_quant_type": quant_type,
                "bnb_4bit_compute_dtype": compute_dtype,
                "bnb_4bit_use_double_quant": quantization.double_quant,
            },
            components_to_quantize=components,
        )

    def _apply_scheduler(self, pipeline: DiffusionPipeline, scheduler: DiffusionSchedulerConfig) -> None:
        import diffusers

        if scheduler.type is not None:
            class_name, preset = _SCHEDULER_ALIASES[scheduler.type]
            scheduler_class = getattr(diffusers, class_name, None)

            if scheduler_class is None:
                raise ValueError(
                    f"Scheduler alias '{scheduler.type.value}' maps to '{class_name}', "
                    f"which is not available in the installed diffusers version."
                )

            logging.info(f"Component '{self.id}': switching scheduler to {class_name} ({scheduler.type.value})")
        else:
            scheduler_class = type(pipeline.scheduler)
            preset = {}

            logging.info(f"Component '{self.id}': reconfiguring scheduler {scheduler_class.__name__} with options {list(scheduler.options)}")

        pipeline.scheduler = scheduler_class.from_config(pipeline.scheduler.config, **preset, **scheduler.options)

    def _get_quantizable_components(self) -> List[str]:
        return []

    def _get_pipeline_class(self, method: Optional[TMethod]) -> Type[DiffusionPipeline]:
        raise NotImplementedError("Pipeline class loader not implemented.")

    def _get_pipeline_dtype(self, device: torch.device) -> torch.dtype:
        import torch

        if device.type in ("cuda", "mps"):
            return self._get_accelerated_dtype()

        return torch.float32

    def _get_accelerated_dtype(self) -> torch.dtype:
        import torch

        return torch.bfloat16

    def _get_cpu_offload(self) -> Optional[DiffusionCpuOffload]:
        return None

    def _get_vae_tiling(self) -> bool:
        return True

    def _get_scheduler(self) -> Optional[DiffusionSchedulerConfig]:
        return getattr(self.config, "scheduler", None)
