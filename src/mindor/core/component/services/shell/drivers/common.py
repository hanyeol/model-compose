from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Optional, Dict, List, Any
from collections.abc import AsyncIterable, AsyncIterator
from abc import abstractmethod
from mindor.dsl.schema.action import ShellActionConfig
from mindor.core.foundation.streaming.iterators import StreamChunkIterator, StreamIterator
from mindor.core.foundation.variable.array import ArrayValue
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.utils.iterators import BatchSourceIterator
from ..base import ComponentActionContext
from ....action.base import ComponentAction
import asyncio

if TYPE_CHECKING:
    from mindor.core.component.base import ComponentService

class ShellAction(ComponentAction):
    config: ShellActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: ShellActionConfig,
        base_dir: Optional[str],
        env: Optional[Dict[str, str]],
    ):
        super().__init__(owner, config)

        self.base_dir: Optional[str] = base_dir
        self.env: Optional[Dict[str, str]] = env

    async def run(self, context: ComponentActionContext) -> Any:
        command    = await context.render_array(self.config.command)
        stdin      = await context.render_variable(self.config.stdin) if self.config.stdin is not None else None
        batch_size = await context.render_variable(self.config.batch_size)
        streaming  = await context.render_variable(self.config.streaming)

        params = await self._resolve_params(context)

        is_stdin_fragmented = isinstance(stdin, StreamChunkIterator) and stdin.is_fragmented

        is_single_input  = not isinstance(command, (list, StreamIterator, AsyncIterator))
        is_direct_output = not self.config.output or self.config.output == "${result}"

        if isinstance(command, (StreamIterator, AsyncIterator)):
            async def _stream_output_generator():
                async for batch_commands, batch_stdins in BatchSourceIterator((command, [ stdin ] if is_stdin_fragmented else stdin), batch_size=batch_size or 1):
                    batch_results = await self._process_batch(batch_commands, batch_stdins, params, streaming, context.cancellation_token)
                    for result in batch_results:
                        if streaming:
                            async def _stream_chunk_generator(result=result, scope=f"stream:{id(result)}"):
                                async for chunk in result:
                                    context.register_source("result[]", chunk, scope=scope)
                                    yield (await context.render_variable(self.config.output, scope=scope)) if not is_direct_output else chunk

                            yield StreamChunkIterator(_stream_chunk_generator(), is_fragmented=True)
                        else:
                            context.register_source("result", result)
                            yield (await context.render_variable(self.config.output)) if not is_direct_output else result

            if isinstance(command, StreamChunkIterator) and command.is_fragmented:
                return StreamChunkIterator(_stream_output_generator(), is_fragmented=True)

            return _stream_output_generator()
        else:
            results: List[Any] = []
            async for batch_commands, batch_stdins in BatchSourceIterator((command, [ stdin ] if is_stdin_fragmented else stdin), batch_size=batch_size or 1):
                batch_results = await self._process_batch(batch_commands, batch_stdins, params, streaming, context.cancellation_token)
                for result in batch_results:
                    if streaming:
                        async def _stream_chunk_generator(result=result, scope=f"stream:{id(result)}"):
                            async for chunk in result:
                                context.register_source("result[]", chunk, scope=scope)
                                yield (await context.render_variable(self.config.output, scope=scope)) if not is_direct_output else chunk

                        results.append(StreamChunkIterator(_stream_chunk_generator(), is_fragmented=True))
                    else:
                        results.append(result)

            result = results[0] if is_single_input else results
            context.register_source("result", result)

            return (await context.render_variable(self.config.output)) if not streaming and not is_direct_output else result

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        working_dir  = await context.render_variable(self.config.working_dir)
        env          = await context.render_variable({ **(self.env or {}), **(self.config.env or {}) })
        timeout      = await context.render_scalar(self.config.timeout, "time") if self.config.timeout else None
        success_when = await context.render_scalar(self.config.success_when, int)
        fail_when    = await context.render_scalar(self.config.fail_when, int)

        working_dir = self._resolve_working_directory(working_dir)

        if isinstance(success_when, int):
            success_when = [ success_when ]

        if isinstance(fail_when, int):
            fail_when = [ fail_when ]

        return {
            "working_dir":  working_dir,
            "env":          env,
            "timeout":      timeout,
            "success_when": success_when,
            "fail_when":    fail_when,
        }

    async def _process_batch(
        self,
        commands: List[ArrayValue],
        stdins: List[Any],
        params: Dict[str, Any],
        streaming: bool,
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Any]:
        return await asyncio.gather(*[
            self._process(command, stdin, params, streaming, cancellation_token)
            for command, stdin in zip(commands, stdins)
        ])

    async def _process(
        self,
        command: ArrayValue,
        stdin: Any,
        params: Dict[str, Any],
        streaming: bool,
        cancellation_token: Optional[CancellationToken] = None,
    ) -> Any:
        command = await command.collect()

        if streaming:
            return self._stream_command(command, stdin=stdin, params=params, cancellation_token=cancellation_token)

        return await self._run_command(command, stdin=stdin, params=params, cancellation_token=cancellation_token)

    def _resolve_working_directory(self, working_dir: Optional[str]) -> Optional[str]:
        return working_dir

    def _as_stdin_stream(self, stdin: Any) -> Optional[AsyncIterable[bytes]]:
        if isinstance(stdin, str):
            stdin = stdin.encode("utf-8")

        if isinstance(stdin, (bytes, bytearray)):
            async def _once() -> AsyncIterator[bytes]:
                yield bytes(stdin)

            return _once()

        if isinstance(stdin, AsyncIterable):
            return stdin

        raise TypeError(f"shell stdin must be bytes, str, or an async byte stream; got {type(stdin).__name__}")

    def _evaluate_exit_code(
        self,
        command: List[str],
        exit_code: int,
        stderr: str,
        success_when: Optional[List[int]],
        fail_when: Optional[List[int]],
    ) -> None:
        if success_when is not None or fail_when is not None:
            if success_when is not None and exit_code in success_when:
                return

            if fail_when is not None and exit_code not in fail_when:
                return
        else:
            if exit_code == 0:
                return

        message = f"Command failed with exit code {exit_code}: {' '.join(command)}"

        if stderr:
            message = f"{message}\n{stderr}"

        raise RuntimeError(message)

    @abstractmethod
    async def _run_command(
        self,
        command: List[str],
        *,
        stdin: Any,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    def _stream_command(
        self,
        command: List[str],
        *,
        stdin: Any,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> AsyncIterator[str]:
        pass
