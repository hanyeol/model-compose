from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Optional, Dict, List, Any
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

if TYPE_CHECKING:
    from mcp.types import ContentBlock
    from mcp.types import Resource, TextResourceContents, BlobResourceContents, GetPromptResult, Prompt
    from mcp import ClientSession, Tool

class McpSession:
    def __init__(self, session: ClientSession):
        self._session: ClientSession = session

    async def call_tool(
        self,
        name: str,
        arguments: Optional[Dict[str, Any]] = None,
        raise_on_error: bool = True
    ) -> Optional[List[ContentBlock]]:
        result = await self._session.call_tool(name, arguments)

        if result.is_error:
            if raise_on_error:
                raise RuntimeError(f"Tool '{name}' failed with: {result.content}")

            return None

        return result.content

    async def list_tools(self) -> List[Tool]:
        result = await self._session.list_tools()
        return result.tools

    async def read_resource(self, uri: str) -> List[Union[TextResourceContents, BlobResourceContents]]:
        result = await self._session.read_resource(uri)

        return result.contents

    async def list_resources(self) -> List[Resource]:
        result = await self._session.list_resources()

        return result.resources

    async def get_prompt(self, name: str, arguments: Optional[Dict[str, Any]] = None) -> GetPromptResult:
        return await self._session.get_prompt(name, arguments)

    async def list_prompts(self) -> List[Prompt]:
        result = await self._session.list_prompts()

        return result.prompts

    async def ping(self) -> bool:
        try:
            await self._session.send_ping()

            return True
        except Exception:
            return False

class McpClient:
    def __init__(self, url: str, headers: Optional[Dict[str, str]] = None):
        self.url: str = url
        self.headers: Optional[Dict[str, str]] = headers

    @asynccontextmanager
    async def session(self) -> AsyncGenerator[McpSession, None]:
        # Enter the transport task group and ClientSession in the caller's task so
        # anyio's cancel scope is owned by that same task. Entering lazily and
        # exiting from a different task (the previous design) turned transport-side
        # HTTP errors into CancelledError and bypassed retry/on_error — see #135.
        from mcp import ClientSession

        async with self._open_transport() as streams:
            read_stream, write_stream = streams[0], streams[1]

            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                yield McpSession(session)

    @asynccontextmanager
    async def _open_transport(self):
        # `streamable_http_client` only manages the lifecycle of an HTTP client
        # it creates itself; we must close the one we supply to attach headers.
        from mcp.client.streamable_http import streamable_http_client
        import httpx2

        async with httpx2.AsyncClient(headers=self.headers) as http_client:
            async with streamable_http_client(self.url, http_client=http_client) as streams:
                yield streams
