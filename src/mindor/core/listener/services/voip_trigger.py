from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Optional, Dict, List, Tuple, Any
from mindor.dsl.schema.listener import VoipTriggerListenerConfig
from mindor.core.foundation.variable.renderer import VariableRenderer
from mindor.core.foundation.voip.call import VoipCall
from mindor.core.foundation.voip.registry import VoipCallRegistry, VoipDialRegistry
from mindor.core.foundation.voip.backends.asterisk.call import AsteriskVoipCall
from mindor.core.logger import logging
from ..base import ListenerService, ListenerType, register_listener
from urllib.parse import urlsplit, parse_qs
import asyncio, http, ulid

if TYPE_CHECKING:
    from websockets.asyncio.server import Server, ServerConnection

class VoipTriggerContext:
    def __init__(self, call: VoipCall):
        self.call: VoipCall = call
        self.renderer: VariableRenderer = VariableRenderer(self._resolve_source)

    async def render_variable(self, template: Any) -> Any:
        return await self.renderer.render(template)

    async def _resolve_source(self, key: str, index: Optional[int], scope: Optional[str]) -> Any:
        if key == "call":
            return self.call.to_dict()

        raise KeyError(f"Unknown source: {key}")

@register_listener(ListenerType.VOIP_TRIGGER)
class VoipTriggerListener(ListenerService):
    config: VoipTriggerListenerConfig

    # Process-wide registries shared with the voip-channel component. Lives on
    # the class so component actions can reach them without an instance handle.
    _call_registry: VoipCallRegistry = VoipCallRegistry()
    _dial_registry: VoipDialRegistry = VoipDialRegistry()

    def __init__(self, id: str, config: VoipTriggerListenerConfig, daemon: bool):
        super().__init__(id, config, daemon)

        self.server: Optional[Server] = None

        self._connection_count: int = 0

    @classmethod
    def get_call_registry(cls) -> VoipCallRegistry:
        return cls._call_registry

    @classmethod
    def get_dial_registry(cls) -> VoipDialRegistry:
        return cls._dial_registry

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [ "websockets>=14.0" ]

    async def _serve(self) -> None:
        from websockets.asyncio.server import serve, basic_auth

        process_request = self._process_request

        if self.config.username is not None:
            authenticate = basic_auth(credentials=(self.config.username, self.config.password))

            async def _authenticate(connection, request):
                return self._process_request(connection, request) or await authenticate(connection, request)

            process_request = _authenticate

        self.server = await serve(
            self._handle_connection,
            self.config.host,
            self.config.port,
            process_request=process_request,
            select_subprotocol=lambda connection, protocols: protocols[0] if protocols else None,
            compression=None,
        )

        logging.info("Waiting for calls on ws://%s:%d%s", self.config.host, self.config.port, self.config.path)

        await self.server.wait_closed()

    async def _shutdown(self) -> None:
        if self.server:
            self.server.close()
            await self.server.wait_closed()
            self.server = None

    def _process_request(self, connection: ServerConnection, request: Any) -> Any:
        if urlsplit(request.path).path != self.config.path:
            return connection.respond(http.HTTPStatus.NOT_FOUND, "Not found\n")

        # The other party of an outgoing call is already on the line, and the call
        # was asked for by a workflow here, so incoming-call screening is skipped.
        if not self._dial_registry.contains(self._get_dial_id(request.path)):
            if self.config.workflow is None:
                logging.warning("Rejected a call: this listener has no workflow for incoming calls")

                return connection.respond(http.HTTPStatus.FORBIDDEN, "Incoming calls are not accepted\n")

            # Refusing the connection makes Asterisk's Dial() fail, so the dialplan
            # can play a busy message or try somewhere else.
            if 0 < self.config.max_concurrent_count <= self._connection_count:
                logging.warning("Rejected a call: %d call(s) already in progress", self._connection_count)

                return connection.respond(http.HTTPStatus.SERVICE_UNAVAILABLE, "Busy\n")

        return None

    async def _handle_connection(self, websocket: ServerConnection) -> None:
        self._connection_count += 1

        try:
            query = parse_qs(urlsplit(websocket.request.path).query)

            try:
                call = await AsteriskVoipCall.accept(
                    websocket,
                    id=str(ulid.ulid()),
                    caller=query.get("caller", [ None ])[0],
                    callee=query.get("callee", [ None ])[0],
                )
            except Exception as e:
                logging.error("Rejected a call: %s", e or type(e).__name__)

                return

            dial_id = self._get_dial_id(websocket.request.path)

            if dial_id is not None:
                await self._handle_outgoing_call(call, dial_id)
            else:
                await self._handle_call(call)
        finally:
            self._connection_count -= 1

    async def _handle_call(self, call: VoipCall) -> None:
        self._call_registry.register(call)
        workflow_task: Optional[asyncio.Task] = None

        logging.info("Call %s started: %r -> %r", call.id, call.caller, call.callee)

        try:
            workflow_task = asyncio.create_task(self._run_workflow(call))
            await call.serve()
        finally:
            self._call_registry.unregister(call.id)

            logging.info("Call %s ended", call.id)

        # The workflow sees its caller audio end and may still have work to do
        # after the call, such as writing a summary, so it is left to finish.
        await workflow_task

    async def _handle_outgoing_call(self, call: VoipCall, dial_id: str) -> None:
        """Carry a call that a `dial` action placed. The workflow that dialed drives it."""
        self._call_registry.register(call)

        try:
            await call.answer()

            # Returning closes the connection, which hangs up on a call nobody is waiting for.
            if self._dial_registry.resolve(dial_id, call):
                logging.info("Call %s connected: %r -> %r", call.id, call.caller, call.callee)

                await call.serve()

                logging.info("Call %s ended", call.id)
        finally:
            self._call_registry.unregister(call.id)

    async def _run_workflow(self, call: VoipCall) -> None:
        from mindor.core.controller import ControllerService
        from mindor.core.controller.base import TaskStatus

        controller = ControllerService.get_shared_instance()

        try:
            if self.config.auto_answer:
                await call.answer()

            context = VoipTriggerContext(call)
            workflow_id = await context.render_variable(self.config.workflow)
            input: Dict[str, Any] = await context.render_variable(self.config.input) if self.config.input is not None else {
                "call_id": call.id,
                "caller":  call.caller,
                "callee":  call.callee,
            }

            state = await controller.run_workflow(workflow_id, input)

            if state.status == TaskStatus.FAILED:
                logging.error("Call %s: workflow '%s' failed: %s", call.id, workflow_id, state.error)
        except Exception as e:
            logging.error("Call %s: failed to run its workflow: %s", call.id, e)
        finally:
            if self.config.hangup_on_finish:
                await call.hangup()

    def _get_dial_id(self, path: str) -> Optional[str]:
        return parse_qs(urlsplit(path).query).get("dial", [ None ])[0]
