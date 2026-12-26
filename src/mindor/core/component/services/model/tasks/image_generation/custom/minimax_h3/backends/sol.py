from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Optional, List, Dict, Union, Tuple, Any
import math

from mindor.dsl.schema.action import ModelActionConfig, ImageGenerationActionMethod
from mindor.core.component.base import ComponentService
from mindor.core.foundation.variable.image import collect_images, convert_images
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.logger import logging
from ......base import ComponentActionContext, ModelTaskDriver
from ..base import (
    MinimaxH3ImageGenerationBaseDriver,
    MinimaxH3ImageGenerationGenerateAction,
    MinimaxH3ImageGenerationEditAction,
    _MINIMAX_H3_IMAGE_SAMPLE_STEPS,
)
from PIL import Image as PILImage

if TYPE_CHECKING:
    import torch

_MINIMAX_H3_SM120_CAPABILITY = (12, 0)
_SOL_ATTN_HEAD_DIM = 128

class SolAttnMinimaxH3ImageProcessor:
    """Diffusers attention processor that routes MiniMax-H3-Image self-attention through Sol-Attn.

    Mirrors the upstream `MiniMaxH3ImageAttnProcessor` but replaces
    :func:`dispatch_attention_fn` with Sol-Attn's compiled ``flex_attention``
    kernel when the call is a long packed sequence of bfloat16 128-dim heads.
    Short sequences (the two token-refiner blocks), non-bf16 or non-128 cases,
    and the trailing dense window all delegate to the inherited dense path
    from the upstream processor.
    """
    _attention_backend = None
    _parallel_config = None

    def __init__(
        self,
        tau: float,
        thresh_type: str,
        dense_steps: Optional[int],
        step_off: Optional[float],
    ):
        self.tau: float = float(tau)
        self.thresh_type: str = str(thresh_type)
        self.dense_steps: int = int(dense_steps) if dense_steps is not None else 0
        self.step_off: float = float(step_off) if step_off is not None else 0.0

        self._current_step: int = 0
        self._total_steps: int = 0

        # Threshold below which a packed sequence is treated as the short
        # token-refiner stream and routed to dense attention. H3-Image's
        # text-refiner stream is capped around a few hundred tokens; the real
        # packed image sequence is in the millions at 4K.
        self._min_sparse_seq_len: int = 4096

    def begin_steps(self, total_steps: int) -> None:
        self._total_steps = total_steps
        self._current_step = 0

    def advance_step(self) -> None:
        self._current_step += 1

    def _is_trailing_dense(self) -> bool:
        if self._total_steps <= 0:
            return False

        remaining_steps = max(0, self._total_steps - self._current_step)

        if self.dense_steps > 0:
            dense_from_count = remaining_steps <= self.dense_steps
        else:
            dense_from_count = False

        if self.step_off > 0.0:
            fraction = min(max(self.step_off, 0.0), 1.0)
            dense_from_fraction = remaining_steps <= int(math.ceil(self._total_steps * fraction))
        else:
            dense_from_fraction = False

        return dense_from_count or dense_from_fraction

    def __call__(
        self,
        attn: Any,
        hidden_states: torch.Tensor,
        rotary_emb: Optional[tuple[torch.Tensor, torch.Tensor]] = None,
        attention_mask: Optional[torch.Tensor] = None,
    ) -> torch.Tensor:
        import torch

        # Fall back to the upstream dense processor whenever Sol-Attn is a
        # structural mismatch (short refiner stream, non-bf16, head_dim != 128,
        # mask present) or when the trailing-dense window is active.
        seq_len = hidden_states.shape[1]
        dense_fallback = any((
            seq_len < self._min_sparse_seq_len,
            hidden_states.dtype != torch.bfloat16,
            attention_mask is not None,
            self._is_trailing_dense(),
        ))

        if dense_fallback:
            return self._fallback(attn, hidden_states, rotary_emb, attention_mask)

        if attn.fused_projections:
            query, key, value = attn.to_qkv(hidden_states).chunk(3, dim=-1)
        else:
            query = attn.to_q(hidden_states)
            key = attn.to_k(hidden_states)
            value = attn.to_v(hidden_states)

        query = query.unflatten(-1, (attn.heads, -1))
        key = key.unflatten(-1, (attn.heads, -1))
        value = value.unflatten(-1, (attn.heads, -1))

        query = attn.norm_q(query)
        key = attn.norm_k(key)

        if rotary_emb is not None:
            from diffusers.models.transformers.transformer_minimax_h3_image import _apply_rotary_emb

            query = _apply_rotary_emb(query, *rotary_emb)
            key = _apply_rotary_emb(key, *rotary_emb)

        if query.shape[-1] != _SOL_ATTN_HEAD_DIM:
            # head_dim is fixed by the checkpoint, but guard anyway so a
            # misconfigured block won't hit the SM120 kernel's shape asserts.
            return self._fallback_from_qkv(attn, query, key, value, attention_mask)

        try:
            from sol_attn_blackwell import sol_attn_flex

            hidden_states = sol_attn_flex(query, key, value, tau=self.tau, thresh_type=self.thresh_type)
        except Exception as exc:
            logging.warning(f"Sol-Attn flex path failed ({type(exc).__name__}: {exc}); falling back to dense SDPA.")
            return self._fallback_from_qkv(attn, query, key, value, attention_mask)

        hidden_states = hidden_states.flatten(2, 3).type_as(query)
        hidden_states = attn.to_out[0](hidden_states)
        hidden_states = attn.to_out[1](hidden_states)

        return hidden_states

    @staticmethod
    def _fallback(
        attn: Any,
        hidden_states: torch.Tensor,
        rotary_emb: Optional[tuple[torch.Tensor, torch.Tensor]],
        attention_mask: Optional[torch.Tensor],
    ) -> torch.Tensor:
        from diffusers.models.transformers.transformer_minimax_h3_image import MiniMaxH3ImageAttnProcessor

        return MiniMaxH3ImageAttnProcessor().__call__(attn, hidden_states, rotary_emb, attention_mask)

    @staticmethod
    def _fallback_from_qkv(
        attn: Any,
        query: torch.Tensor,
        key: torch.Tensor,
        value: torch.Tensor,
        attention_mask: Optional[torch.Tensor],
    ) -> torch.Tensor:
        from diffusers.models.attention_dispatch import dispatch_attention_fn

        hidden_states = dispatch_attention_fn(
            query, key, value,
            attn_mask=attention_mask,
            dropout_p=0.0,
            is_causal=False,
        )

        hidden_states = hidden_states.flatten(2, 3).type_as(query)
        hidden_states = attn.to_out[0](hidden_states)
        hidden_states = attn.to_out[1](hidden_states)

        return hidden_states

class MinimaxH3SolImageGenerationTaskDriver(MinimaxH3ImageGenerationBaseDriver):
    """MiniMax-H3-Image driver that routes main-block self-attention through Sol-Attn on SM120."""

    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.sol_attn_processor: Optional[SolAttnMinimaxH3ImageProcessor] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [
            *(super()._get_setup_requirements() or []),
            "mindor-sol-attn-blackwell@git+https://github.com/hanyeol/mindor-sol-attn-blackwell.git@v2.0",
        ]

    async def _load_model(self) -> None:
        await super()._load_model()

        self.sol_attn_processor = self._install_sol_attn_processor()

    async def _unload_model(self) -> None:
        await super()._unload_model()

        self.sol_attn_processor = None

    def _install_sol_attn_processor(self) -> SolAttnMinimaxH3ImageProcessor:
        import torch

        if torch.cuda.is_available():
            capability = torch.cuda.get_device_capability(self.device if self.device is not None else 0)

            if capability != _MINIMAX_H3_SM120_CAPABILITY:
                logging.info(
                    f"Sol-Attn kernels are validated only for SM{_MINIMAX_H3_SM120_CAPABILITY[0] * 10 + _MINIMAX_H3_SM120_CAPABILITY[1]} "
                    f"Blackwell consumer GPUs; detected SM{capability[0] * 10 + capability[1]} — "
                    f"attempting the flex_attention path anyway (falls back to dense attention on failure)."
                )
        else:
            logging.info("CUDA is not available; Sol-Attn requested but the flex_attention path cannot run — dense fallback will be used.")

        try:
            from sol_attn_blackwell import apply_inductor_fix_if_needed

            apply_inductor_fix_if_needed()
        except Exception as exc:
            logging.warning(f"Sol-Attn inductor fix skipped: {exc}")

        sol_cfg = self._first_action_sol_attn_config()
        tau = 1.0
        thresh_type = "diag"
        dense_steps: Optional[int] = None
        step_off: Optional[float] = None

        if sol_cfg is not None:
            tau         = float(sol_cfg.tau) if not isinstance(sol_cfg.tau, str) else tau
            thresh_type = str(sol_cfg.thresh_type)
            dense_steps = int(sol_cfg.dense_steps) if isinstance(sol_cfg.dense_steps, int) else None
            step_off    = float(sol_cfg.step_off) if isinstance(sol_cfg.step_off, (int, float)) else None

        processor = SolAttnMinimaxH3ImageProcessor(
            tau=tau,
            thresh_type=thresh_type,
            dense_steps=dense_steps,
            step_off=step_off,
        )

        # The two token-refiner blocks are left on the upstream dense processor;
        # sparse routing has no measurable benefit on their short text-only
        # stream and the processor already shortcuts to dense if invoked there.
        for block in self.pipeline.transformer.transformer_blocks:
            block.attn.set_processor(processor)

        return processor

    def _first_action_sol_attn_config(self) -> Optional[Any]:
        # The processor is installed per transformer stack, so every action on
        # a sol-backend component shares the same Sol-Attn tuning. Pick the
        # first action that provides overrides; warn when actions disagree.
        chosen = None

        for action in getattr(self.config, "actions", []) or []:
            sol_attn = getattr(getattr(action, "params", None), "sol_attn", None)

            if sol_attn is None:
                continue

            if chosen is None:
                chosen = sol_attn

                continue

            if sol_attn.model_dump() != chosen.model_dump():
                logging.warning(
                    "Multiple MiniMax-H3-Image actions on this component declare different sol_attn overrides; "
                    "using the first action's configuration for the shared transformer."
                )

                break

        return chosen

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        if action.method == ImageGenerationActionMethod.GENERATE:
            return await MinimaxH3SolImageGenerationGenerateAction(
                self.owner,
                action,
                self,
                self.pipeline,
                self.device,
                self.sol_attn_processor
            ).run(context)

        if action.method == ImageGenerationActionMethod.EDIT:
            return await MinimaxH3SolImageGenerationEditAction(
                self.owner,
                action,
                self,
                self.pipeline,
                self.device,
                self.sol_attn_processor
            ).run(context)

        raise ValueError(f"Unknown method: {action.method}")

class MinimaxH3SolImageGenerationGenerateAction(MinimaxH3ImageGenerationGenerateAction):
    config: Any
    driver: MinimaxH3SolImageGenerationTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: Any,
        driver: MinimaxH3SolImageGenerationTaskDriver,
        pipeline: Any,
        device: Optional[torch.device],
        sol_attn_processor: SolAttnMinimaxH3ImageProcessor,
    ):
        super().__init__(owner, config, driver, pipeline, device)

        self.sol_attn_processor: SolAttnMinimaxH3ImageProcessor = sol_attn_processor

    async def _generate_batch(
        self,
        inputs: Any,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[PILImage.Image]:
        (prompts,) = inputs

        def _generate() -> List[PILImage.Image]:
            import torch

            processor = self.sol_attn_processor
            results: List[PILImage.Image] = []

            def _on_step_end(pipeline: Any, step: int, timestep: Any, callback_kwargs: Dict[str, Any]):
                processor.advance_step()

                return callback_kwargs

            for prompt in prompts:
                if params["seed"] is not None:
                    generator = torch.Generator(device=self.pipeline.device).manual_seed(params["seed"])
                else:
                    generator = None

                # H3-Image samples on a fixed 6-step grid; the processor's
                # trailing-dense window is sized against this constant.
                processor.begin_steps(_MINIMAX_H3_IMAGE_SAMPLE_STEPS)

                pipeline_params: Dict[str, Any] = {
                    "prompt":                prompt or "",
                    "height":                params["height"],
                    "width":                 params["width"],
                    "min_generation_area":   params["min_generation_area"],
                    "generator":             generator,
                    "output":                "images",
                    "callback_on_step_end":  _on_step_end,
                }

                output = self.pipeline(**pipeline_params)
                results.extend(list(output))

            return results

        return await self._run_in_executor(_generate)

class MinimaxH3SolImageGenerationEditAction(MinimaxH3ImageGenerationEditAction):
    config: Any
    driver: MinimaxH3SolImageGenerationTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: Any,
        driver: MinimaxH3SolImageGenerationTaskDriver,
        pipeline: Any,
        device: Optional[torch.device],
        sol_attn_processor: SolAttnMinimaxH3ImageProcessor,
    ):
        super().__init__(owner, config, driver, pipeline, device)

        self.sol_attn_processor: SolAttnMinimaxH3ImageProcessor = sol_attn_processor

    async def _generate_batch(
        self,
        inputs: Any,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[PILImage.Image]:
        prompts, images = inputs
        images = await collect_images(images)

        def _generate() -> List[PILImage.Image]:
            import torch

            processor = self.sol_attn_processor
            results: List[PILImage.Image] = []

            def _on_step_end(pipeline: Any, step: int, timestep: Any, callback_kwargs: Dict[str, Any]):
                processor.advance_step()

                return callback_kwargs

            for prompt, images_ in zip(prompts, images):
                images_ = convert_images(images_, "RGB")

                if params["seed"] is not None:
                    generator = torch.Generator(device=self.pipeline.device).manual_seed(params["seed"])
                else:
                    generator = None

                # H3-Image samples on a fixed 6-step grid; the processor's
                # trailing-dense window is sized against this constant.
                processor.begin_steps(_MINIMAX_H3_IMAGE_SAMPLE_STEPS)

                pipeline_params: Dict[str, Any] = {
                    "prompt":                prompt or "",
                    "image":                 images_,
                    "height":                params["height"],
                    "width":                 params["width"],
                    "min_generation_area":   params["min_generation_area"],
                    "generator":             generator,
                    "output":                "images",
                    "callback_on_step_end":  _on_step_end,
                }

                output = self.pipeline(**pipeline_params)
                results.extend(list(output))

            return results

        return await self._run_in_executor(_generate)
