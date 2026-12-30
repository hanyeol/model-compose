from __future__ import annotations
from typing import Optional, TYPE_CHECKING

from typing import Type, Union, Literal, Optional, Dict, List, Tuple, Set, Annotated, Any
from mindor.dsl.schema.component import McpServerComponentConfig
from mindor.dsl.schema.action import ActionConfig, McpServerActionConfig
from mindor.core.utils.transport.mcp_client import McpClient
from mindor.core.utils.shell import run_command_foreground
from mindor.core.machine.service import MachineService
from ..action.base import ComponentAction
from ..base import ComponentService, ComponentType, ComponentGlobalConfigs, register_component
from ..context import ComponentActionContext
import asyncio

if TYPE_CHECKING:
    from mcp.types import ContentBlock

class McpServerAction(ComponentAction):
    config: McpServerActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: McpServerActionConfig,
        client: McpClient
    ):
        super().__init__(owner, config)

        self.client: McpClient = client

    async def run(self, context: ComponentActionContext) -> Any:
        tool      = await context.render_variable(self.config.tool)
        arguments = await context.render_variable(self.config.arguments)

        is_direct_output = not self.config.output or self.config.output == "${response}"

        async with self.client.session() as session:
            response = []

            for content in await session.call_tool(tool, arguments):
                response.append(await self._convert_output_value(content))

        context.register_source("response", response)

        return (await context.render_variable(self.config.output)) if not is_direct_output else response

    async def _convert_output_value(self, content: ContentBlock) -> Any:
        from mcp.types import (
            TextContent, ImageContent, AudioContent, ResourceLink, EmbeddedResource,
            TextResourceContents, BlobResourceContents,
        )

        if isinstance(content, EmbeddedResource):
            if isinstance(content.resource, TextResourceContents):
                return content.resource.text

            if isinstance(content.resource, BlobResourceContents):
                return content.resource.blob

            return None

        if isinstance(content, (ImageContent, AudioContent)):
            return content.data

        if isinstance(content, TextContent):
            return content.text

        if isinstance(content, ResourceLink):
            return content.uri

        return None

@register_component(ComponentType.MCP_SERVER)
class McpServerComponent(ComponentService):
    def __init__(
        self,
        id: str,
        config: McpServerComponentConfig,
        global_configs: ComponentGlobalConfigs,
        machine_service: Optional[MachineService],
        daemon: bool,
    ):
        super().__init__(id, config, global_configs, machine_service, daemon)

        self.client: Optional[McpClient] = None 

    async def _setup(self) -> None:
        if self.config.manage.scripts.install:
            for command in self.config.manage.scripts.install:
                await run_command_foreground(
                    command,
                    working_dir=self.config.manage.working_dir,
                    env=self.config.manage.env,
                )

        if self.config.manage.scripts.build:
            for command in self.config.manage.scripts.build:
                await run_command_foreground(
                    command,
                    working_dir=self.config.manage.working_dir,
                    env=self.config.manage.env,
                )

    async def _teardown(self):
        if self.config.manage.scripts.clean:
            for command in self.config.manage.scripts.clean:
                await run_command_foreground(
                    command,
                    working_dir=self.config.manage.working_dir,
                    env=self.config.manage.env,
                )

    async def _start(self) -> None:
        base_url = f"http://localhost:{self.config.port}" + (self.config.base_path or "")
        self.client = McpClient(base_url, self.config.headers)

        await super()._start()

    async def _stop(self) -> None:
        await super()._stop()

        self.client = None

    async def _serve(self) -> None:
        if self.config.manage.scripts.start:
            await run_command_foreground(
                self.config.manage.scripts.start,
                working_dir=self.config.manage.working_dir,
                env=self.config.manage.env,
            )

    async def _is_ready(self) -> bool:
        try:
            _, writer = await asyncio.open_connection("localhost", self.config.port)
            writer.close()
            await writer.wait_closed()
            return True
        except (ConnectionRefusedError, OSError):
            return False

    async def _run(self, action: ActionConfig, context: ComponentActionContext) -> Any:
        return await McpServerAction(
            self,
            action,
            self.client
        ).run(context)
