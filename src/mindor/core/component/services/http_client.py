from typing import Type, Union, Literal, Optional, Dict, List, Tuple, Set, Annotated, Any
from abc import ABC, abstractmethod
from mindor.dsl.schema.component import HttpClientComponentConfig
from mindor.dsl.schema.action import ActionConfig, HttpClientActionConfig, HttpClientCompletionType, HttpClientCompletionConfig
from mindor.dsl.schema.transport.http import HttpEventStreamFormat
from mindor.core.listener import HttpCallbackListener
from mindor.core.utils.transport.http_client import HttpClient, StreamResourcePayload
from mindor.core.utils.transport.http_status import is_status_code_matched
from mindor.core.foundation.rate_limit import RateLimiter
from mindor.core.foundation.streaming.http import HttpEventStreamResource
from mindor.core.foundation.streaming.iterators import StreamChunkIterator
from mindor.core.foundation.streaming.resources import StreamResource
from mindor.core.machine.service import MachineService
from ..action.base import ComponentAction
from ..base import ComponentService, ComponentType, ComponentGlobalConfigs, register_component
from ..context import ComponentActionContext
from datetime import datetime, timedelta, timezone
import asyncio, json

class HttpClientCompletion(ABC):
    def __init__(self, config: HttpClientCompletionConfig):
        self.config: HttpClientCompletionConfig = config

    @abstractmethod
    async def run(self, context: ComponentActionContext, client: HttpClient) -> Any:
        pass

class HttpClientPollingCompletion(HttpClientCompletion):
    async def run(self, context: ComponentActionContext, client: HttpClient) -> Any:
        url_or_path  = await self._resolve_url_or_path(context)
        method       = await context.render_variable(self.config.method)
        params       = await context.render_variable(self.config.params)
        body         = await self._resolve_body(context)
        headers      = await context.render_variable(self.config.headers)
        success_when = await context.render_scalar(self.config.success_when, str)
        fail_when    = await context.render_scalar(self.config.fail_when, str)
        interval     = await context.render_scalar(self.config.interval, "time", 5.0)
        timeout      = await context.render_scalar(self.config.timeout, "time", 300.0)

        if isinstance(success_when, str):
            success_when = [ success_when ]

        if isinstance(fail_when, str):
            fail_when = [ fail_when ]

        deadline = datetime.now(timezone.utc) + timedelta(seconds=timeout)

        await asyncio.sleep(interval)

        while datetime.now(timezone.utc) < deadline:
            response, status_code = await client.request(url_or_path, method, params, body, headers, raise_on_error=False)
            context.register_source("result", response)

            status = await context.render_scalar(self.config.status, str)

            if status:
                if status in (success_when or []):
                    return response

                if status in (fail_when or []):
                    raise RuntimeError(f"Polling failed: status '{status}' matched a failure condition")
            else: # use status code
                if is_status_code_matched(status_code, success_when or []):
                    return response

                if is_status_code_matched(status_code, fail_when or []):
                    raise RuntimeError(f"Polling failed: status code '{status_code}' matched a failure condition")

            await asyncio.sleep(interval)

        raise TimeoutError(f"Polling timed out after {timeout}")

    async def _resolve_url_or_path(self, context: ComponentActionContext) -> str:
        if self.config.path:
            return await context.render_variable(self.config.path)

        return await context.render_variable(self.config.endpoint)

    async def _resolve_body(self, context: ComponentActionContext) -> Any:
        body = await context.render_variable(self.config.body)

        if isinstance(body, StreamResource):
            return StreamResourcePayload(body)

        return body

class HttpClientCallbackCompletion(HttpClientCompletion):
    async def run(self, context: ComponentActionContext, client: HttpClient) -> Any:
        callback_id = await context.render_variable(self.config.wait_for)
        future: asyncio.Future = asyncio.get_running_loop().create_future()
        HttpCallbackListener.register_pending_future(callback_id, future)

        return await future

class HttpClientAction(ComponentAction):
    config: HttpClientActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: HttpClientActionConfig,
        client: HttpClient
    ):
        super().__init__(owner, config)

        self.client: HttpClient = client
        self.completion: HttpClientCompletion = None

        if self.config.completion:
            self._configure_completion()

    def _configure_completion(self) -> None:
        if self.config.completion.type == HttpClientCompletionType.POLLING:
            self.completion = HttpClientPollingCompletion(self.config.completion)
            return
        
        if self.config.completion.type == HttpClientCompletionType.CALLBACK:
            self.completion = HttpClientCallbackCompletion(self.config.completion)
            return
        
        raise ValueError(f"Unsupported http completion type: {self.config.completion.type}")

    async def run(self, context: ComponentActionContext) -> Any:
        url_or_path = await self._resolve_url_or_path(context)
        method      = await context.render_variable(self.config.method)
        params      = await context.render_variable(self.config.params)
        body        = await self._resolve_body(context)
        headers     = await context.render_variable(self.config.headers)
        timeout     = await context.render_scalar(self.config.timeout, "time")

        is_direct_output = not self.config.output or self.config.output == "${response}"

        response = await self.client.request(url_or_path, method, params, body, headers, timeout=timeout)

        if isinstance(response, HttpEventStreamResource):
            async def _stream_chunk_generator(response=response, scope=f"stream:{id(response)}"):
                try:
                    async for chunk in response:
                        context.register_source("response[]", self._convert_stream_chunk(chunk, self.config.stream_format), scope=scope)
                        yield (await context.render_variable(self.config.output, scope=scope)) if not is_direct_output else chunk
                finally:
                    await response.close()

            return StreamChunkIterator(_stream_chunk_generator(), is_fragmented=self.config.stream_fragmented)

        context.register_source("response", response)

        if self.completion:
            is_direct_output = not self.config.output or self.config.output == "${result}"

            result = await self.completion.run(context, self.client)

            if isinstance(result, HttpEventStreamResource):
                async def _stream_chunk_generator(result=result, scope=f"stream:{id(result)}"):
                    try:
                        async for chunk in result:
                            context.register_source("result[]", self._convert_stream_chunk(chunk, self.config.completion.stream_format), scope=scope)
                            yield (await context.render_variable(self.config.output, scope=scope)) if not is_direct_output else chunk
                    finally:
                        await result.close()

                return StreamChunkIterator(_stream_chunk_generator(), is_fragmented=self.config.completion.stream_fragmented)

            context.register_source("result", result)

        return (await context.render_variable(self.config.output)) if not is_direct_output else (result if self.completion else response)

    async def _resolve_url_or_path(self, context: ComponentActionContext) -> str:
        if self.config.path:
            return await context.render_variable(self.config.path)

        return await context.render_variable(self.config.endpoint)

    async def _resolve_body(self, context: ComponentActionContext) -> Any:
        body = await context.render_variable(self.config.body)

        if isinstance(body, StreamResource):
            return StreamResourcePayload(body)

        return body

    def _convert_stream_chunk(self, chunk: bytes, format: HttpEventStreamFormat) -> Any:
        if format == HttpEventStreamFormat.JSON:
            try:
                return json.loads(chunk)
            except:
                return None

        if format == HttpEventStreamFormat.TEXT:
            return chunk.decode("utf-8", errors="replace")

        return chunk

@register_component(ComponentType.HTTP_CLIENT)
class HttpClientComponent(ComponentService):
    def __init__(
        self,
        id: str,
        config: HttpClientComponentConfig,
        global_configs: ComponentGlobalConfigs,
        machine_service: Optional[MachineService],
        daemon: bool,
    ):
        super().__init__(id, config, global_configs, machine_service, daemon)

        self.client: Optional[HttpClient] = None

        self._rate_limiter: Optional[RateLimiter] = None

    async def _start(self) -> None:
        self.client = HttpClient(self.config.base_url, self.config.headers)

        if self.config.rate_limit:
            self._rate_limiter = RateLimiter(self.config.rate_limit)

        await super()._start()

    async def _stop(self) -> None:
        await super()._stop()

        if self.client:
            await self.client.close()
            self.client = None

        self._rate_limiter = None

    async def _run(self, action: ActionConfig, context: ComponentActionContext) -> Any:
        if self._rate_limiter:
            await self._rate_limiter.acquire()

        return await HttpClientAction(
            self,
            action,
            self.client
        ).run(context)
