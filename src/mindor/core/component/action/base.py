from __future__ import annotations

from typing import Any, Callable, TYPE_CHECKING
from mindor.dsl.schema.action.impl.common import CommonActionConfig

if TYPE_CHECKING:
    from ..base import ComponentService

class ComponentAction:
    config: CommonActionConfig

    def __init__(self, owner: ComponentService, config: CommonActionConfig):
        self.owner  = owner
        self.config = config

    async def _run_in_executor(self, fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        return await self.owner.run_in_executor(fn, *args, **kwargs)
