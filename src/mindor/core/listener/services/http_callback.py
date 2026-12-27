from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Optional, Dict, List, Tuple, Callable, Any
from collections.abc import AsyncIterator
from mindor.dsl.schema.listener import HttpCallbackListenerConfig, HttpCallbackConfig
from mindor.core.utils.transport.http_request import parse_request_body, parse_options_header
from mindor.core.utils.uvicorn import create_uvicorn_server
from mindor.core.foundation.variable.renderer import VariableRenderer
from mindor.core.foundation.variable.scalar import ScalarValueRenderer, ScalarT, ScalarCaster
from ..base import ListenerService, ListenerType, register_listener
from threading import Lock
import asyncio

if TYPE_CHECKING:
    from fastapi import FastAPI, APIRouter, Request
    from fastapi.responses import Response
    import uvicorn

class HttpCallbackContext:
    def __init__(
        self,
        body: Optional[Any],
        query: Optional[Dict[str, str]],
        bulk: bool,
        item: Optional[str]
    ):
        self.body: Optional[Any] = body
        self.query: Optional[Dict[str, str]] = query
        self.bulk: bool = bulk
        self.item: Optional[str] = item
        self.renderer: VariableRenderer = VariableRenderer(self._resolve_source)

    async def items(self) -> AsyncIterator["HttpCallbackContext"]:
        for item in await self._items():
            yield HttpCallbackContext(item, self.query, False, None)

    async def render_variable(self, value: str) -> Any:
        return await self.renderer.render(value)

    async def render_scalar(
        self,
        value: Any,
        caster: ScalarCaster,
        default: Optional[ScalarT] = None,
    ) -> Optional[ScalarT]:
        return await ScalarValueRenderer().render(await self.render_variable(value), caster, default)

    async def _items(self) -> List[Any]:
        item = await self.renderer.render(self.item) if self.item else self.body

        if self.bulk:
            if not isinstance(item, list):
               raise TypeError("Expected a list because 'bulk' is true, but got a non-list")
            return item

        return [ item ]

    async def _resolve_source(self, key: str, index: Optional[int], scope: Optional[str]) -> Any:
        if key == "body" or key == "item":
            return self.body

        if key == "query":
            return self.query

        raise KeyError(f"Unknown source: {key}")

@register_listener(ListenerType.HTTP_CALLBACK)
class HttpCallbackListener(ListenerService):
    _pending_futures: Dict[str, asyncio.Future] = {}
    _pending_futures_lock: Lock = Lock()

    def __init__(self, id: str, config: HttpCallbackListenerConfig, daemon: bool):
        super().__init__(id, config, daemon)

        self.server: Optional[uvicorn.Server] = None
        self.app: Optional[FastAPI] = None
        self.router: Optional[APIRouter] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [
            *(super()._get_setup_requirements() or []),
            "fastapi",
            "uvicorn"
        ]

    async def _setup(self) -> None:
        from fastapi import FastAPI, APIRouter, Request
        from fastapi.responses import Response

        # FastAPI resolves postponed handler annotations in the module globals.
        globals()["Request"] = Request
        globals()["Response"] = Response

        self.app = FastAPI(openapi_url=None, docs_url=None, redoc_url=None)
        self.router = APIRouter()

        self._configure_routes()
        self.app.include_router(self.router, prefix=self.config.base_path or "")

    def _configure_routes(self) -> None:
        for callback in self.config.callbacks:
            self.router.add_api_route(
                path=callback.path,
                endpoint=self._make_callback_handler(callback),
                methods=[callback.method],
                name=f"callback_{callback.path.strip('/').replace('/', '_')}",
            )

    def _make_callback_handler(self, callback: HttpCallbackConfig) -> Callable:
        async def _handler(request: Request) -> Response:
            content_type, _ = parse_options_header(request.headers, "Content-Type")
            body, query = await parse_request_body(request, content_type), dict(request.query_params)
            context = HttpCallbackContext(body, query, callback.bulk, callback.item)
            succeeded = await self._is_callback_succeeded(callback, context)

            if succeeded is None:
                return Response(status_code=200)

            async for item in context.items():
                callback_id = await item.render_variable(callback.identify_by) if callback.identify_by else "__callback__"
                future: asyncio.Future = self._get_pending_future(callback_id)

                if future:
                    if succeeded:
                        future.set_result((await item.render_variable(callback.result)) if callback.result else item.body)
                    else:
                        future.set_exception(RuntimeError(f"Task failed for '{callback_id}'"))

                    self._remove_pending_future(callback_id)

            return Response(status_code=200)

        return _handler

    async def _is_callback_succeeded(self, callback: HttpCallbackConfig, context: HttpCallbackContext) -> bool:
        status       = await context.render_variable(callback.status)
        success_when = await context.render_scalar(callback.success_when, str)
        fail_when    = await context.render_scalar(callback.fail_when, str)

        if isinstance(success_when, str):
            success_when = [ success_when ]

        if isinstance(fail_when, str):
            fail_when = [ fail_when ]

        if status:
            if status in (success_when or []):
                return True

            if status in (fail_when or []):
                return False

            return None

        return True

    async def _serve(self) -> None:
        self.server = create_uvicorn_server(
            self.app,
            host=self.config.host,
            port=self.config.port,
            log_level="info"
        )
        try:
            await self.server.serve()
        finally:
            self.server = None
 
    async def _shutdown(self) -> None:
        if self.server:
            self.server.should_exit = True

    def _get_pending_future(self, id: str) -> Optional[asyncio.Future]:
        with self._pending_futures_lock:
            return self._pending_futures.get(id)

    def _remove_pending_future(self, id: str) -> None:
        with self._pending_futures_lock:
            self._pending_futures.pop(id, None)

    @classmethod
    def register_pending_future(cls, id: str, future: asyncio.Future) -> None:
        with cls._pending_futures_lock:
            cls._pending_futures[id] = future
