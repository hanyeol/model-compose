from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Optional, Dict, List, Any
from collections.abc import AsyncIterator
from abc import ABC, abstractmethod
from mindor.dsl.schema.action import WebBrowserActionConfig, WebBrowserActionMethod
from mindor.core.foundation.streaming.iterators import StreamChunkIterator, StreamIterator
from mindor.core.foundation.streaming.video import VideoStreamResource
from mindor.core.foundation.media.encoding import VideoAudioEncodingParams
from mindor.core.foundation.variable.atomic import AtomicDict
from PIL import Image as PILImage
from ....action.base import ComponentAction
from ....action.media import VideoAudioEncodingResolver
from ..base import ComponentActionContext

if TYPE_CHECKING:
    from mindor.core.component.base import ComponentService

class WebBrowserCookie(AtomicDict):
    def __log__(self) -> str:
        return f"<WebBrowserCookie name={self.get('name')!r} domain={self.get('domain')!r}>"

class WebBrowserLocalStorageValue(AtomicDict):
    def __log__(self) -> str:
        return f"<WebBrowserLocalStorageValue name={self.get('name')!r}>"

class WebBrowserSession(ABC):
    """Abstract browser session exposing high-level browser actions."""
    @abstractmethod
    async def navigate(self, url: str, wait_until: str, timeout: float) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def wait_for(
        self,
        selector: Optional[str],
        xpath: Optional[str],
        condition: str,
        timeout: float
    ) -> None:
        pass

    @abstractmethod
    async def extract(
        self,
        selector: Optional[str],
        xpath: Optional[str],
        extract_mode: str,
        attribute: Optional[str],
        multiple: bool
    ) -> Any:
        pass

    @abstractmethod
    async def screenshot(
        self,
        full_page: bool,
        selector: Optional[str],
        format: str,
        quality: Optional[int]
    ) -> PILImage.Image:
        pass

    @abstractmethod
    async def capture_video(
        self,
        url: Optional[str],
        selector: Optional[str],
        include_video_track: bool,
        include_audio_track: bool,
        encoding: Optional[VideoAudioEncodingParams],
        duration: Optional[float],
    ) -> VideoStreamResource:
        pass

    @abstractmethod
    async def evaluate(self, expression: str) -> Any:
        pass

    @abstractmethod
    async def click(
        self,
        selector: Optional[str],
        xpath: Optional[str],
        x: Optional[int],
        y: Optional[int],
        timeout: float
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def input(
        self,
        selector: Optional[str],
        xpath: Optional[str],
        text: str,
        clear_first: bool,
        timeout: float
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def scroll(
        self,
        selector: Optional[str],
        xpath: Optional[str],
        x: Optional[int],
        y: Optional[int]
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def get_cookies(self, urls: Optional[List[str]]) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    async def set_cookies(self, cookies: List[Dict[str, Any]]) -> None:
        pass

    @abstractmethod
    async def get_local_storage(self) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    async def set_local_storage(self, values: List[Dict[str, Any]]) -> None:
        pass

    @abstractmethod
    async def close(self) -> None:
        pass

class WebBrowserAction(ComponentAction):
    config: WebBrowserActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: WebBrowserActionConfig,
        timeout: Optional[str]
    ):
        super().__init__(owner, config)

        self.timeout = timeout

    async def run(self, context: ComponentActionContext, session: WebBrowserSession) -> Any:
        timeout = await context.render_scalar(self.config.timeout or self.timeout, "time", 30.0)

        is_direct_output = not self.config.output or self.config.output == "${result}"

        result = await self._dispatch(context, self.config.method, session, timeout)

        if isinstance(result, (StreamIterator, AsyncIterator)):
            async def _stream_chunk_generator(result=result, scope=f"stream:{id(result)}"):
                async for chunk in result:
                    context.register_source("result[]", chunk, scope=scope)
                    yield (await context.render_variable(self.config.output, scope=scope)) if not is_direct_output else chunk

            return StreamChunkIterator(_stream_chunk_generator(), is_fragmented=True)
        else:
            context.register_source("result", result)

            return (await context.render_variable(self.config.output)) if not is_direct_output else result

    async def _dispatch(
        self,
        context: ComponentActionContext,
        method: WebBrowserActionMethod,
        session: WebBrowserSession,
        timeout: float,
    ) -> Any:
        # Navigation
        if method == WebBrowserActionMethod.NAVIGATE:
            url        = await context.render_variable(self.config.url)
            wait_until = await context.render_variable(self.config.wait_until)

            if url is None:
                raise ValueError("'url' must be specified for 'navigate' method")

            return await session.navigate(url, wait_until, timeout)

        # Query
        if method == WebBrowserActionMethod.WAIT_FOR:
            selector  = await context.render_variable(self.config.selector) if self.config.selector else None
            xpath     = await context.render_variable(self.config.xpath) if self.config.xpath else None
            condition = await context.render_variable(self.config.condition)

            return await session.wait_for(selector, xpath, condition, timeout)

        if method == WebBrowserActionMethod.EXTRACT:
            selector     = await context.render_variable(self.config.selector) if self.config.selector else None
            xpath        = await context.render_variable(self.config.xpath) if self.config.xpath else None
            extract_mode = await context.render_variable(self.config.extract_mode)
            attribute    = await context.render_scalar(self.config.attribute, str)
            multiple     = await context.render_scalar(self.config.multiple, bool)

            if selector:
                if isinstance(selector, dict):
                    return { key: await session.extract(expr, None, extract_mode, attribute, multiple) for key, expr in selector.items() }
                if isinstance(selector, list):
                    return [ await session.extract(expr, None, extract_mode, attribute, multiple) for expr in selector ]
                return await session.extract(selector, None, extract_mode, attribute, multiple)

            if xpath:
                if isinstance(xpath, dict):
                    return { key: await session.extract(None, expr, extract_mode, attribute, multiple) for key, expr in xpath.items() }
                if isinstance(xpath, list):
                    return [ await session.extract(None, expr, extract_mode, attribute, multiple) for expr in xpath ]
                return await session.extract(None, xpath, extract_mode, attribute, multiple)

            return await session.extract(None, None, extract_mode, attribute, multiple)

        if method == WebBrowserActionMethod.SCREENSHOT:
            selector  = await context.render_variable(self.config.selector) if self.config.selector else None
            full_page = await context.render_scalar(self.config.full_page, bool)
            format    = await context.render_variable(self.config.format)
            quality   = await context.render_variable(self.config.quality)

            return await session.screenshot(full_page, selector, format, quality)

        # Media capture
        if method == WebBrowserActionMethod.CAPTURE_VIDEO:
            url                 = await context.render_variable(self.config.url) if self.config.url else None
            selector            = await context.render_variable(self.config.selector) if self.config.selector else None
            include_video_track = await context.render_scalar(self.config.include_video_track, bool)
            include_audio_track = await context.render_scalar(self.config.include_audio_track, bool)
            encoding            = await VideoAudioEncodingResolver().resolve(context, self.config.encoding) if self.config.encoding else None
            duration            = await context.render_scalar(self.config.duration, "time") if self.config.duration else None

            return await session.capture_video(url, selector, include_video_track, include_audio_track, encoding, duration)

        # Interaction
        if method == WebBrowserActionMethod.CLICK:
            selector = await context.render_variable(self.config.selector) if self.config.selector else None
            xpath    = await context.render_variable(self.config.xpath) if self.config.xpath else None
            x        = await context.render_variable(self.config.x)
            y        = await context.render_variable(self.config.y)

            return await session.click(selector, xpath, x, y, timeout)

        if method == WebBrowserActionMethod.INPUT_TEXT:
            selector    = await context.render_variable(self.config.selector) if self.config.selector else None
            xpath       = await context.render_variable(self.config.xpath) if self.config.xpath else None
            text        = await context.render_variable(self.config.text)
            clear_first = await context.render_scalar(self.config.clear_first, bool)

            if text is None:
                raise ValueError("'text' must be specified for 'input-text' method")

            return await session.input(selector, xpath, text, clear_first, timeout)

        if method == WebBrowserActionMethod.SCROLL:
            selector = await context.render_variable(self.config.selector) if self.config.selector else None
            xpath    = await context.render_variable(self.config.xpath) if self.config.xpath else None
            x        = await context.render_scalar(self.config.x, int)
            y        = await context.render_scalar(self.config.y, int)

            return await session.scroll(selector, xpath, x, y)

        if method == WebBrowserActionMethod.EVALUATE:
            expression = await context.render_variable(self.config.expression)

            if expression is None:
                raise ValueError("'expression' must be specified for 'evaluate' method")

            return await session.evaluate(expression)

        # State
        if method == WebBrowserActionMethod.GET_COOKIES:
            urls = await context.render_variable(self.config.urls) if self.config.urls else None

            return [ WebBrowserCookie(cookie) for cookie in await session.get_cookies(urls) ]

        if method == WebBrowserActionMethod.SET_COOKIES:
            cookies = await context.render_variable(self.config.cookies)

            if cookies is None:
                raise ValueError("'cookies' must be specified for 'set-cookies' method")

            return await session.set_cookies(cookies)

        if method == WebBrowserActionMethod.GET_LOCAL_STORAGE:
            return [ WebBrowserLocalStorageValue(value) for value in await session.get_local_storage() ]

        if method == WebBrowserActionMethod.SET_LOCAL_STORAGE:
            values = await context.render_variable(self.config.values)

            if values is None:
                raise ValueError("'values' must be specified for 'set-local-storage' method")

            return await session.set_local_storage(values)

        raise ValueError(f"Unsupported web-browser action method: {method}")
