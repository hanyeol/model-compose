from __future__ import annotations
from typing import Any
from mindor.dsl.schema.action import ModelActionConfig
from ......base import ComponentActionContext
from ..base import MinimaxH3TextToVideoTaskAction, MinimaxH3TextToVideoBaseDriver

class MinimaxH3TorchTextToVideoTaskDriver(MinimaxH3TextToVideoBaseDriver):
    """MiniMax-H3 driver using diffusers' default attention dispatch (SDPA / FlashAttention / xformers)."""

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await MinimaxH3TextToVideoTaskAction(
            self.owner,
            action,
            self,
            self.pipeline
        ).run(context)
