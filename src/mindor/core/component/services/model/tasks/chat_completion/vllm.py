from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Type, Union, Literal, Optional, Dict, List, Tuple, Set, Annotated, Any
from collections.abc import AsyncIterator
from mindor.dsl.schema.action import ModelActionConfig, HuggingfaceChatCompletionModelActionConfig
from mindor.dsl.schema.action.impl.model.tasks.chat_completion.impl.common import ResponseFormatType
from mindor.dsl.schema.component.impl.model.tasks.chat_completion.impl.vllm import VllmChatCompletionModelComponentConfig
from mindor.dsl.schema.common.model.tool import ModelTool
from mindor.dsl.schema.component.impl.model.tasks.chat_completion.impl.common import ToolCallParserConfig, ReasoningParserConfig
from mindor.core.foundation.streaming.iterators import StreamIterator
from ...base import ModelTaskType, ModelDriverType, register_model_task_driver
from ...base import VllmModelTaskDriver, ComponentActionContext
from ..text_generation.vllm import VllmTextGenerationTaskAction
from .common import ChatChoicesBuilder, ToolCallParser, ReasoningParser
from .huggingface import HuggingfaceToolBuilder

if TYPE_CHECKING:
    from mindor.core.component.base import ComponentService
    from vllm import AsyncLLMEngine, SamplingParams
    from vllm.sampling_params import GuidedDecodingParams
    from transformers.tokenization_utils_base import PreTrainedTokenizerBase

class VllmChatCompletionTaskAction(VllmTextGenerationTaskAction):
    config: HuggingfaceChatCompletionModelActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: HuggingfaceChatCompletionModelActionConfig,
        engine: AsyncLLMEngine,
        tokenizer: PreTrainedTokenizerBase,
        tools: Optional[List[ModelTool]] = None,
        chat_template: Optional[str] = None,
        tool_call_parser: Optional[ToolCallParserConfig] = None,
        reasoning_parser: Optional[ReasoningParserConfig] = None,
        stream_interval: int = 1,
    ):
        super().__init__(owner, config, engine, stream_interval)

        self.tokenizer: PreTrainedTokenizerBase = tokenizer
        self.tools: Optional[List[ModelTool]] = tools
        self.chat_template: Optional[str] = chat_template
        self.tool_call_parser: Optional[ToolCallParser] = ToolCallParser(tool_call_parser) if tool_call_parser else None
        self.reasoning_parser: Optional[ReasoningParser] = ReasoningParser(reasoning_parser) if reasoning_parser else None

    async def _prepare_input(self, context: ComponentActionContext) -> Union[str, List[str], AsyncIterator[str]]:
        messages             = await context.render_variable(self.config.messages)
        tools                = await context.render_variable(self.config.tools)
        chat_template_kwargs = await context.render_variable(self.config.chat_template_kwargs)

        tools = HuggingfaceToolBuilder(self.tools or []).build(tools) or None

        if isinstance(messages, (StreamIterator, AsyncIterator)):
            async def _iterate_prompts(batch_messages):
                async for messages in batch_messages:
                    yield await self._run_in_executor(self._build_chat_prompt, messages, tools, chat_template_kwargs)

            return _iterate_prompts(messages)

        if isinstance(messages, list) and len(messages) > 0 and isinstance(messages[0], list):
            def _list_prompts(batch_messages):
                return [ self._build_chat_prompt(messages, tools, chat_template_kwargs) for messages in batch_messages ]

            return await self._run_in_executor(_list_prompts, messages)

        return await self._run_in_executor(self._build_chat_prompt, messages, tools, chat_template_kwargs)

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        response_format = await context.render_variable(self.config.response_format)

        if response_format is not None and response_format.type != ResponseFormatType.TEXT:
            if self.reasoning_parser is not None:
                # vLLM has no lazy-grammar primitive, so applying the constraint from the first
                # token would force the reasoning span into the response shape — which makes the
                # model skip reasoning entirely. Refuse the combo instead of degrading silently.
                raise ValueError(
                    "vllm driver does not support reasoning_parser together with response_format "
                    "(the grammar would apply during the reasoning span and break the model's "
                    "thinking). Use the llamacpp driver, or drop one of the two settings."
                )

            params["sampling"].guided_decoding = self._build_guided_decoding(response_format)

        return params

    def _process_sequences(
        self,
        sequences: Union[List[str], List[AsyncIterator[str]]],
        streaming: bool
    ) -> Any:
        builder = ChatChoicesBuilder(self.tool_call_parser, self.reasoning_parser)

        if streaming:
            return builder.stream(sequences)

        return builder.build(sequences)

    def _build_chat_prompt(
        self,
        messages: Union[Dict[str, Any], List[Dict[str, Any]]],
        tools: Optional[List[Dict[str, Any]]],
        chat_template_kwargs: Optional[Dict[str, Any]] = None,
    ) -> str:
        return self.tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
            **({ "tools": tools } if tools else {}),
            **({ "chat_template": self.chat_template } if self.chat_template else {}),
            **(chat_template_kwargs or {}),
        )

    def _build_guided_decoding(self, response_format: Any) -> GuidedDecodingParams:
        from vllm.sampling_params import GuidedDecodingParams

        if response_format.type == ResponseFormatType.JSON_OBJECT:
            return GuidedDecodingParams(json={ "type": "object" })

        if response_format.type == ResponseFormatType.JSON_SCHEMA:
            return GuidedDecodingParams(json=response_format.json_schema)

        if response_format.type == ResponseFormatType.GRAMMAR:
            return GuidedDecodingParams(grammar=response_format.grammar)

        raise ValueError(f"Unsupported response_format type: {response_format.type}")

@register_model_task_driver(ModelTaskType.CHAT_COMPLETION, ModelDriverType.VLLM)
class VllmChatCompletionTaskDriver(VllmModelTaskDriver):
    config: VllmChatCompletionModelComponentConfig

    async def _run(
        self,
        action: ModelActionConfig,
        context: ComponentActionContext
    ) -> Any:
        return await VllmChatCompletionTaskAction(
            self.owner,
            action,
            self.engine,
            self.tokenizer,
            self.config.tools,
            self.config.chat_template,
            self.config.tool_call_parser,
            self.config.reasoning_parser,
            self.engine_args.stream_interval or 1,
        ).run(context)
