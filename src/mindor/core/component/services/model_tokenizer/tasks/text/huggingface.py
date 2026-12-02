from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Dict, List, Any
from collections.abc import AsyncIterator
from mindor.dsl.schema.action import ModelTokenizerActionConfig
from mindor.dsl.schema.action.impl.model_tokenizer.tasks.common import ModelTokenizerMethod
from mindor.core.foundation.streaming.iterators import StreamIterator, StreamChunkIterator
from mindor.core.foundation.variable.array import ArrayValue
from mindor.core.utils.iterators import BatchSourceIterator
from .....action.base import ComponentAction
from ...base import ModelTokenizerTaskType, ModelTokenizerDriverType, register_model_tokenizer_task_driver
from ...base import HuggingfaceModelTokenizerTaskDriver, ComponentActionContext

if TYPE_CHECKING:
    from mindor.core.component.base import ComponentService

class HuggingfaceTextModelTokenizerTaskAction(ComponentAction):
    config: ModelTokenizerActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: ModelTokenizerActionConfig,
        tokenizer: Any
    ):
        super().__init__(owner, config)

        self.tokenizer = tokenizer

    async def run(self, context: ComponentActionContext) -> Any:
        value      = await self._prepare_input(self.config.method, context)
        batch_size = await context.render_variable(self.config.batch_size)

        params = await self._resolve_params(self.config.method, context)

        is_single_input  = not isinstance(value, (list, StreamIterator, AsyncIterator))
        is_direct_output = not self.config.output or self.config.output == "${result}"

        if isinstance(value, (StreamIterator, AsyncIterator)):
            async def _stream_output_generator():
                async for batch_inputs in BatchSourceIterator(value, batch_size=batch_size or 1):
                    batch_results = await self._process(self.config.method, batch_inputs, params)
                    for result in batch_results:
                        context.register_source("result", result)
                        yield (await context.render_variable(self.config.output)) if not is_direct_output else result

            if isinstance(value, StreamChunkIterator) and value.is_fragmented:
                return StreamChunkIterator(_stream_output_generator(), is_fragmented=True)

            return _stream_output_generator()
        else:
            results: List[Any] = []
            async for batch_inputs in BatchSourceIterator(value, batch_size=batch_size or 1):
                batch_results = await self._process(self.config.method, batch_inputs, params)
                results.extend(batch_results)

            result = results[0] if is_single_input else results
            context.register_source("result", result)

            return (await context.render_variable(self.config.output)) if not is_direct_output else result

    async def _prepare_input(self, method: ModelTokenizerMethod, context: ComponentActionContext) -> Any:
        if method == ModelTokenizerMethod.ENCODE:
            return await context.render_text(self.config.text)

        if method == ModelTokenizerMethod.DECODE:
            return await context.render_array(self.config.token_ids, item_is_list=True)

        if method == ModelTokenizerMethod.COUNT:
            return await context.render_text(self.config.text)

        raise ValueError(f"Unsupported tokenizer method: {method}")

    async def _resolve_params(self, method: ModelTokenizerMethod, context: ComponentActionContext) -> Dict[str, Any]:
        if method == ModelTokenizerMethod.ENCODE:
            max_length         = await context.render_scalar(self.config.max_length, int)
            padding            = await context.render_variable(self.config.padding)
            truncation         = await context.render_variable(self.config.truncation)
            additional_returns = await context.render_variable(self.config.additional_returns) or []

            encode_params: Dict[str, Any] = {}
            if max_length is not None:
                encode_params["max_length"] = max_length
            if padding:
                encode_params["padding"] = "max_length" if max_length is not None else True
            if truncation:
                encode_params["truncation"] = True
            if "special_tokens_mask" in additional_returns:
                encode_params["return_special_tokens_mask"] = True
            if "offset_mapping" in additional_returns:
                encode_params["return_offsets_mapping"] = True
            if "length" in additional_returns:
                encode_params["return_length"] = True

            return {
                "encode_params":      encode_params,
                "additional_returns": additional_returns,
            }

        if method == ModelTokenizerMethod.DECODE:
            skip_special_tokens = await context.render_scalar(self.config.skip_special_tokens, bool)

            return {
                "skip_special_tokens": skip_special_tokens,
            }

        if method == ModelTokenizerMethod.COUNT:
            return {}

        raise ValueError(f"Unsupported tokenizer method: {method}")

    async def _process(self, method: ModelTokenizerMethod, inputs: List[Any], params: Dict[str, Any]) -> List[Any]:
        if method == ModelTokenizerMethod.ENCODE:
            return await self._encode(inputs, params)

        if method == ModelTokenizerMethod.DECODE:
            return await self._decode(inputs, params)

        if method == ModelTokenizerMethod.COUNT:
            return await self._count(inputs, params)

        raise ValueError(f"Unsupported tokenizer method: {method}")

    async def _encode(self, texts: List[str], params: Dict[str, Any]) -> List[Dict[str, Any]]:
        def _encode() -> List[Dict[str, Any]]:
            outputs = self.tokenizer(texts, **params["encode_params"])

            results: List[Dict[str, Any]] = []
            for index in range(len(texts)):
                result: Dict[str, Any] = { "input_ids": outputs["input_ids"][index] }
                if "attention_mask" in outputs:
                    result["attention_mask"] = outputs["attention_mask"][index]
                for key in params["additional_returns"]:
                    if key in outputs:
                        result[key] = outputs[key][index]
                results.append(result)

            return results

        return await self._run_in_executor(_encode)

    async def _decode(self, token_ids: List[ArrayValue], params: Dict[str, Any]) -> List[Dict[str, str]]:
        collected = [ await ids.collect() for ids in token_ids ]

        def _decode() -> List[Dict[str, str]]:
            outputs = self.tokenizer.batch_decode(
                collected,
                skip_special_tokens=params["skip_special_tokens"],
            )

            return [ { "text": text } for text in outputs ]

        return await self._run_in_executor(_decode)

    async def _count(self, texts: List[str], params: Dict[str, Any]) -> List[Dict[str, int]]:
        def _count() -> List[Dict[str, int]]:
            outputs = self.tokenizer(texts)

            return [ { "count": len(outputs["input_ids"][index]) } for index in range(len(texts)) ]

        return await self._run_in_executor(_count)

@register_model_tokenizer_task_driver(ModelTokenizerTaskType.TEXT, ModelTokenizerDriverType.HUGGINGFACE)
class HuggingfaceTextModelTokenizerTaskDriver(HuggingfaceModelTokenizerTaskDriver):
    async def run(self, action: ModelTokenizerActionConfig, context: ComponentActionContext) -> Any:
        return await HuggingfaceTextModelTokenizerTaskAction(
            self.owner,
            action,
            self.tokenizer
        ).run(context)
