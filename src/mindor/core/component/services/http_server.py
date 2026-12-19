from typing import Type, Union, Literal, Optional, Dict, List, Tuple, Set, Annotated, Callable, Any
from abc import ABC, abstractmethod
from mindor.dsl.schema.component import HttpServerComponentConfig
from mindor.dsl.schema.action import ActionConfig, HttpServerActionConfig, HttpServerCompletionType, HttpServerCompletionConfig
from mindor.dsl.schema.transport.http import HttpEventStreamFormat
from mindor.core.listener import HttpCallbackListener
from mindor.core.utils.transport.http_client import HttpClient, StreamResourcePayload
from mindor.core.utils.transport.http_status import is_status_code_matched
from mindor.core.foundation.streaming.http import HttpEventStreamResource
from mindor.core.foundation.streaming.iterators import StreamChunkIterator
from mindor.core.foundation.streaming.resources import StreamResource
from mindor.core.utils.shell import run_command_foreground
from ..action.base import ComponentAction
from ..base import ComponentService, ComponentType, ComponentGlobalConfigs, register_component
from ..context import ComponentActionContext
from datetime import datetime, timedelta, timezone
import asyncio, json

class HttpServerCompletion(ABC):
    def __init__(self, config: HttpServerCompletionConfig):
        self.config: HttpServerCompletionConfig = config

    @abstractmethod
    async def run(self, context: ComponentActionContext, client: HttpClient) -> Any:
        pass

class HttpServerPollingCompletion(HttpServerCompletion):
    async def run(self, context: ComponentActionContext, client: HttpClient) -> Any:
        path         = await context.render_variable(self.config.path)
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
            response, status_code = await client.request(path or "", method, params, body, headers, raise_on_error=False)
            context.register_source("result", response)

            status = await context.render_scalar(self.config.status, str)

            if status:
                if status in (success_when or []):
                    return response

                if status in (fail_when or []):
                    raise RuntimeError(f"Polling failed: status '{status}' matched a failure condition.")
            else: # use status code
                if is_status_code_matched(status_code, success_when or []):
                    return response

                if is_status_code_matched(status_code, fail_when or []):
                    raise RuntimeError(f"Polling failed: status code '{status_code}' matched a failure condition.")

            await asyncio.sleep(interval)

        raise TimeoutError(f"Polling timed out after {timeout}.")

    async def _resolve_body(self, context: ComponentActionContext) -> Any:
        body = await context.render_variable(self.config.body)

        if isinstance(body, StreamResource):
            return StreamResourcePayload(body)

        return body

class HttpServerCallbackCompletion(HttpServerCompletion):
    async def run(self, context: ComponentActionContext, client: HttpClient) -> Any:
        callback_id = await context.render_scalar(self.config.wait_for, str, "__callback__")
        future: asyncio.Future = asyncio.get_running_loop().create_future()
        HttpCallbackListener.register_pending_future(callback_id, future)

        return await future

class HttpServerAction(ComponentAction):
    config: HttpServerActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: HttpServerActionConfig,
        client: HttpClient
    ):
        super().__init__(owner, config)

        self.client: HttpClient = client
        self.completion: HttpServerCompletion = None

        if self.config.completion:
            self._configure_completion()

    def _configure_completion(self) -> None:
        if self.config.completion.type == HttpServerCompletionType.POLLING:
            self.completion = HttpServerPollingCompletion(self.config.completion)
            return
        
        if self.config.completion.type == HttpServerCompletionType.CALLBACK:
            self.completion = HttpServerCallbackCompletion(self.config.completion)
            return
        
        raise ValueError(f"Unsupported http completion type: {self.config.completion.type}")

    async def run(self, context: ComponentActionContext) -> Any:
        path    = await context.render_variable(self.config.path)
        method  = await context.render_variable(self.config.method)
        params  = await context.render_variable(self.config.params)
        body    = await self._resolve_body(context)
        headers = await context.render_variable(self.config.headers)

        is_direct_output = not self.config.output or self.config.output == "${response}"

        response = await self.client.request(path or "", method, params, body, headers)

        if isinstance(response, HttpEventStreamResource):
            async def _stream_chunk_generator(response=response, scope=f"stream:{id(response)}"):
                try:
                    async for chunk in response:
                        context.register_source("response[]", self._convert_stream_chunk(chunk, self.config.stream_format), scope=scope)
                        yield (await context.render_variable(self.config.output, scope=scope)) if not is_direct_output else chunk
                finally:
                    await response.close()

            return StreamChunkIterator(_stream_chunk_generator(), resource=response)

        context.register_source("response", response)

        result = None

        if self.completion:
            is_direct_output = not self.config.output or self.config.output == "${result}"

            result = await self.completion.run(context, self.client)

            if isinstance(result, HttpEventStreamResource):
                async def _stream_chunk_generator(result=result, scope=f"stream:{id(result)}"):
                    try:
                        async for chunk in result:
                            context.register_source("result[]", self._convert_stream_chunk(chunk, self.config.stream_format), scope=scope)
                            yield (await context.render_variable(self.config.output, scope=scope)) if not is_direct_output else chunk
                    finally:
                        await result.close()

                return StreamChunkIterator(_stream_chunk_generator(), resource=result)

            context.register_source("result", result)

        return (await context.render_variable(self.config.output)) if not is_direct_output else (result if self.completion else response)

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

@register_component(ComponentType.HTTP_SERVER)
class HttpServerComponent(ComponentService):
    def __init__(
        self,
        id: str,
        config: HttpServerComponentConfig,
        global_configs: ComponentGlobalConfigs,
        daemon: bool
    ):
        super().__init__(id, config, global_configs, daemon)

        self.client: Optional[HttpClient] = None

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
        self.client = HttpClient(base_url, self.config.headers)

        await super()._start()

    async def _stop(self) -> None:
        await super()._stop()

        if self.client:
            await self.client.close()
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
        return await HttpServerAction(
            self,
            action,
            self.client
        ).run(context)
