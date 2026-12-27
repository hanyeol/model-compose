from __future__ import annotations

from typing import Optional, Dict, Tuple, Any
from collections.abc import AsyncIterator
from abc import abstractmethod
from mindor.dsl.schema.action import VoipChannelActionConfig, VoipChannelActionMethod
from mindor.core.foundation.cancellation import CancellationToken, wait_until_cancelled
from mindor.core.foundation.streaming.audio import AudioBufferStreamer, PcmStreamResource
from mindor.core.foundation.streaming.media import MediaSource
from mindor.core.utils.iterators import BatchSourceIterator
from mindor.core.foundation.voip.call import VoipCall
from mindor.core.listener.services.voip_trigger import VoipTriggerListener
from ....action.base import ComponentAction
from ..base import ComponentActionContext
import asyncio

class VoipChannelAction(ComponentAction):
    config: VoipChannelActionConfig

    async def run(self, context: ComponentActionContext) -> Any:
        result = await self._dispatch(self.config.method, context)

        context.register_source("result", result)

        is_direct_output = not self.config.output or self.config.output == "${result}"

        return (await context.render_variable(self.config.output)) if not is_direct_output else result

    async def _place_call(self, context: ComponentActionContext) -> Dict[str, Any]:
        to               = await context.render_scalar(self.config.to, str)
        caller_id        = await context.render_scalar(self.config.caller_id, str)
        timeout          = await context.render_scalar(self.config.timeout, "time")
        hangup_on_finish = await context.render_scalar(self.config.hangup_on_finish, bool)

        # Not being answered is an everyday outcome, so it is a result to branch on rather than an error.
        status, call = await self._dial_until_cancelled(to, caller_id, timeout, context.cancellation_token)

        if call is None:
            return { "id": None, "status": status, "callee": to }

        if hangup_on_finish and context.workflow is not None:
            self._hang_up_on_finish(call, context.workflow.task_id)

        return call.to_dict()

    async def _dial_until_cancelled(
        self,
        to: str,
        caller_id: Optional[str],
        timeout: float,
        cancellation_token: Optional[CancellationToken],
    ) -> Tuple[str, Optional[VoipCall]]:
        dialing = asyncio.ensure_future(self._dial(to, caller_id, timeout))

        if cancellation_token is None:
            return await dialing

        cancelled = asyncio.ensure_future(wait_until_cancelled(cancellation_token))

        try:
            await asyncio.wait([ dialing, cancelled ], return_when=asyncio.FIRST_COMPLETED)

            if not dialing.done():
                raise asyncio.CancelledError()

            return dialing.result()
        finally:
            # Cancelling a dial in progress stops the phone from ringing.
            dialing.cancel()
            cancelled.cancel()
            await asyncio.gather(dialing, cancelled, return_exceptions=True)

    def _hang_up_on_finish(self, call: VoipCall, task_id: str) -> None:
        from mindor.core.controller import ControllerService
        from mindor.core.controller.base import TaskState, TaskStatus

        controller = ControllerService.get_shared_instance()

        async def _hangup_when_task_ends() -> None:
            ended: asyncio.Future = asyncio.get_running_loop().create_future()

            async def _on_task_state(changed_task_id: str, state: TaskState) -> None:
                if changed_task_id == task_id and state.status in (TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED):
                    if not ended.done():
                        ended.set_result(None)

            controller.add_task_state_listener(_on_task_state)

            try:
                await ended
            finally:
                controller.remove_task_state_listener(_on_task_state)

            await call.hangup()

        call.set_hangup_task(asyncio.create_task(_hangup_when_task_ends()))

    @abstractmethod
    async def _dial(self, to: str, caller_id: Optional[str], timeout: float) -> Tuple[str, Optional[VoipCall]]:
        """Ring `to` and return the outcome, with the live call when it was answered."""
        pass

    async def _dispatch(self, method: VoipChannelActionMethod, context: ComponentActionContext) -> Any:
        if method == VoipChannelActionMethod.DIAL:
            return await self._place_call(context)

        call = VoipTriggerListener.get_call_registry().get(await context.render_variable(self.config.call))

        if method == VoipChannelActionMethod.ANSWER:
            await call.answer()
            return call.to_dict()

        if method == VoipChannelActionMethod.RECEIVE:
            return PcmStreamResource(call.subscribe(), {
                "sample_rate": call.sample_rate,
                "channels":    1,
                "bit_depth":   16,
            })

        if method == VoipChannelActionMethod.SEND:
            audio           = await context.render_audio(self.config.audio)
            wait_for_finish = await context.render_scalar(self.config.wait_for_finish, bool)

            return { "status": await call.play(self._stream_pcm(audio, call), wait_for_finish) }

        if method == VoipChannelActionMethod.FLUSH:
            return { "flushed": await call.flush() }

        if method == VoipChannelActionMethod.HANGUP:
            await call.hangup()
            return None

        raise ValueError(f"Unsupported voip channel action method: {method}")

    async def _stream_pcm(self, audio: Any, call: VoipCall) -> AsyncIterator[bytes]:
        frame_size = call.frame_size // 2

        source: Optional[MediaSource] = None

        try:
            async for sources in BatchSourceIterator(audio, batch_size=1):
                for source in sources:
                    async for chunk in AudioBufferStreamer(source, sample_rate=call.sample_rate, channel="mono", frame_size=frame_size):
                        yield chunk.as_pcm_bytes()
        finally:
            # A flush or hangup stops playback midway. Release what was being read
            # so an upstream model does not keep generating audio nobody will hear.
            for resource in (source.stream if source else None, audio):
                closer = getattr(resource, "aclose", None) or getattr(resource, "close", None)

                if closer is not None:
                    await closer()
