from typing import Union, Optional, List, Any
from collections.abc import AsyncIterator
from mindor.dsl.schema.job import ForEachJobConfig
from mindor.core.component import ComponentGlobalConfigs
from mindor.core.foundation.streaming.iterators import StreamIterator, StreamChunkIterator
from mindor.core.utils.iterators import BatchSourceIterator
from mindor.core.utils.tasks import gather_or_cancel
from mindor.core.utils.time import TimeTracker
from mindor.core.logger import logging
from ..base import JobType, JobContext, RoutingTarget, register_job
from .common import CompositeJob
import asyncio, ulid

@register_job(JobType.FOR_EACH)
class ForEachJob(CompositeJob):
    def __init__(self, id: str, config: ForEachJobConfig, global_configs: ComponentGlobalConfigs):
        super().__init__(id, config, global_configs)

    async def _run(
        self,
        context: JobContext,
        run_id: Optional[str],
        default_input: Any,
        is_terminal: bool,
    ) -> Union[Any, RoutingTarget]:
        input      = await context.render_variable(run_id, self.config.input) if self.config.input is not None else self._default_input(context, default_input)
        batch_size = await context.render_variable(run_id, self.config.batch_size)
        streaming  = await context.render_variable(run_id, self.config.streaming)

        await self._started(input)

        input = await self._before_run(context, run_id, input)
        cancellation_token = context.cancellation_token

        is_single_input  = not isinstance(input, (list, StreamIterator, AsyncIterator))
        is_direct_output = not self.config.output or self.config.output == "${output}"

        if isinstance(input, (StreamIterator, AsyncIterator)) or (streaming and not is_single_input):
            async def _stream_output_generator(source=input):
                async for batch_items in BatchSourceIterator(source, batch_size=batch_size or 1):
                    if cancellation_token is not None and cancellation_token.is_cancelled():
                        raise asyncio.CancelledError(cancellation_token.reason or "cancelled")

                    batch_results = await self._run_batch(batch_items, context)
                    for result in batch_results:
                        yield result

            if isinstance(input, StreamChunkIterator) and input.is_fragmented:
                output = StreamChunkIterator(_stream_output_generator(), is_fragmented=True)
            else:
                output = _stream_output_generator()
        else:
            results = []
            async for batch_items in BatchSourceIterator(input, batch_size=batch_size or 1):
                if cancellation_token is not None and cancellation_token.is_cancelled():
                    raise asyncio.CancelledError(cancellation_token.reason or "cancelled")

                results.extend(await self._run_batch(batch_items, context))

            output = results[0] if is_single_input else results

        output = await self._after_run(context, run_id, input, output)

        if not is_direct_output:
            context.register_source(run_id, "output", output)
            output = await context.render_variable(run_id, self.config.output, skip_decode=is_terminal)

        return output

    async def _run_batch(self, batch_items: List[Any], context: JobContext) -> List[Any]:
        return await gather_or_cancel(*[
            self._run_item(item, context) for item in batch_items
        ])

    async def _run_item(self, item: Any, context: JobContext) -> Any:
        run_id: str = ulid.ulid()
        context.workflow.record_run_id(self.id, run_id)

        job_time_tracker = TimeTracker()
        logging.debug(
            "[task-%s] Run '%s' for job '%s:%s' started.",
            context.workflow.task_id,
            run_id,
            self.id,
            context.workflow.workflow_id,
        )

        try:
            context.register_source(run_id, "item", item)

            output = await self._run_inline_job(self.config.do, context, run_id, "do", input=item)

            logging.debug(
                "[task-%s] Run '%s' for job '%s:%s' completed in %.2f seconds.",
                context.workflow.task_id,
                run_id,
                self.id,
                context.workflow.workflow_id,
                job_time_tracker.elapsed(),
            )

            return output
        finally:
            context._sources.pop(run_id, None)
