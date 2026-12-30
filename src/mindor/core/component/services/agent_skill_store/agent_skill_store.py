from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple
from collections.abc import AsyncIterator
from mindor.dsl.schema.component import AgentSkillStoreComponentConfig, AgentSkillRepositoryActions
from mindor.dsl.schema.action import (
    ActionConfig,
    AgentSkillStoreActionConfig,
    AgentSkillStoreActionMethod,
)
from mindor.core.foundation.streaming.iterators import StreamIterator, StreamChunkIterator
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.utils.iterators import BatchSourceIterator
from mindor.core.machine.service import MachineService
from ...action.base import ComponentAction
from ...base import ComponentService, ComponentType, ComponentGlobalConfigs, register_component
from ...context import ComponentActionContext
from .loader import AgentSkill, AgentSkillParser
import asyncio
import ulid

_SKILL_FILENAME = "SKILL.md"

class AgentSkillStoreAction(ComponentAction):
    config: AgentSkillStoreActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: AgentSkillStoreActionConfig,
        repository_component: ComponentService,
        repository_actions: AgentSkillRepositoryActions,
    ):
        super().__init__(owner, config)

        self.repository_component: ComponentService = repository_component
        self.repository_actions: AgentSkillRepositoryActions = repository_actions

        self._parser: AgentSkillParser = AgentSkillParser()

    async def run(self, context: ComponentActionContext) -> Any:
        input, primary_input, is_single_input, is_streaming_input = await self._prepare_input(self.config.method, context)
        batch_size = await context.render_variable(self.config.batch_size)

        params = await self._resolve_params(self.config.method, context)

        is_direct_output = not self.config.output or self.config.output == "${result}"

        if is_streaming_input:
            async def _stream_output_generator():
                async for batch_inputs in BatchSourceIterator(input, batch_size=batch_size or 1):
                    batch_inputs = zip(*batch_inputs) # Transpose per-slot batches into per-request tuples.
                    batch_results = await self._process_batch(self.config.method, batch_inputs, params, context.cancellation_token)
                    for result in batch_results:
                        context.register_source("result", result)
                        yield (await context.render_variable(self.config.output)) if not is_direct_output else result

            if isinstance(primary_input, StreamChunkIterator) and primary_input.is_fragmented:
                return StreamChunkIterator(_stream_output_generator(), is_fragmented=True)

            return _stream_output_generator()
        else:
            results: List[Any] = []
            async for batch_inputs in BatchSourceIterator(input, batch_size=batch_size or 1):
                batch_inputs = zip(*batch_inputs) # Transpose per-slot batches into per-request tuples.
                batch_results = await self._process_batch(self.config.method, batch_inputs, params, context.cancellation_token)
                results.extend(batch_results)

            result = results[0] if is_single_input else results
            context.register_source("result", result)

            return (await context.render_variable(self.config.output)) if not is_direct_output else result

    async def _prepare_input(
        self,
        method: AgentSkillStoreActionMethod,
        context: ComponentActionContext,
    ) -> Tuple[Any, Any, bool, bool]:
        if method == AgentSkillStoreActionMethod.GET:
            name = await context.render_variable(self.config.name)

            is_single_input    = not isinstance(name, (list, StreamIterator, AsyncIterator))
            is_streaming_input = isinstance(name, (StreamIterator, AsyncIterator))

            if is_single_input:
                name = [ name ]

            return (name,), name, is_single_input, is_streaming_input

        raise ValueError(f"Unsupported agent skill store action method: {method}")

    async def _resolve_params(
        self,
        method: AgentSkillStoreActionMethod,
        context: ComponentActionContext,
    ) -> Dict[str, Any]:
        return {}

    async def _process_batch(
        self,
        method: AgentSkillStoreActionMethod,
        inputs: Any,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Any]:
        return await asyncio.gather(*[
            self._process(method, input, params, cancellation_token) for input in inputs
        ])

    async def _process(
        self,
        method: AgentSkillStoreActionMethod,
        input: Any,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> Any:
        if method == AgentSkillStoreActionMethod.GET:
            return await self._get(*input, params=params, cancellation_token=cancellation_token)

        raise ValueError(f"Unsupported agent skill store action method: {method}")

    async def _get(
        self,
        name: str,
        *,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        skill = await self._load_skill(name)

        if skill is None:
            raise LookupError(f"Skill not found: {name}")

        return skill.to_dict()

    async def _load_skill(self, name: str) -> Optional[AgentSkill]:
        """Fetch a single SKILL.md from the repository and parse it."""
        try:
            response = await self.repository_component.run(
                self.repository_actions.get,
                ulid.ulid(),
                { "path": f"{name}/{_SKILL_FILENAME}" },
            )
        except FileNotFoundError:
            return None

        content = response.get("content")

        if content is None:
            return None

        if isinstance(content, (bytes, bytearray)):
            content = content.decode("utf-8")

        return self._parser.parse(name, content)

@register_component(ComponentType.AGENT_SKILL_STORE)
class AgentSkillStoreComponent(ComponentService):
    def __init__(
        self,
        id: str,
        config: AgentSkillStoreComponentConfig,
        global_configs: ComponentGlobalConfigs,
        machine_service: Optional[MachineService],
        daemon: bool,
    ):
        super().__init__(id, config, global_configs, machine_service, daemon)

        self._repository_component: Optional[ComponentService] = None

    async def _start(self) -> None:
        self._repository_component = self._create_component(self.config.repository.component)

        await super()._start()

    async def _run(self, action: ActionConfig, context: ComponentActionContext) -> Any:
        return await AgentSkillStoreAction(
            self,
            action,
            self._repository_component,
            self.config.repository.actions
        ).run(context)
