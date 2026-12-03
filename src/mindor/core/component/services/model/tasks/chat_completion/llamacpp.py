from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Type, Union, Literal, Optional, Dict, List, Tuple, Set, Annotated, Any
from collections.abc import AsyncIterator
from mindor.dsl.schema.action import ModelActionConfig, HuggingfaceChatCompletionModelActionConfig
from mindor.dsl.schema.action.impl.model.tasks.chat_completion.impl.common import ResponseFormatType
from mindor.dsl.schema.component.impl.model.tasks.chat_completion.impl.llamacpp import LlamaCppChatCompletionModelComponentConfig
from mindor.dsl.schema.common.model.tool import ModelTool
from mindor.dsl.schema.component.impl.model.tasks.chat_completion.impl.common import ToolCallParserConfig, ReasoningParserConfig
from mindor.core.foundation.streaming.iterators import StreamIterator
from ...base import ModelTaskType, ModelDriverType, register_model_task_driver
from ...base import LlamaCppModelTaskDriver, ComponentActionContext
from ..text_generation.llamacpp import LlamaCppTextGenerationTaskAction
from .common import ChatChoicesBuilder, ToolCallParser, ReasoningParser
from .huggingface import HuggingfaceToolBuilder
import json

if TYPE_CHECKING:
    from mindor.core.component.base import ComponentService
    from llama_cpp import Llama, LlamaGrammar

class LlamaCppChatCompletionTaskAction(LlamaCppTextGenerationTaskAction):
    config: HuggingfaceChatCompletionModelActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: HuggingfaceChatCompletionModelActionConfig,
        model: Llama,
        tools: Optional[List[ModelTool]] = None,
        chat_template: Optional[str] = None,
        tool_call_parser: Optional[ToolCallParserConfig] = None,
        reasoning_parser: Optional[ReasoningParserConfig] = None,
    ):
        super().__init__(owner, config, model)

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
            formatter = self._resolve_chat_formatter()

            async def _iterate_prompts(batch_messages):
                async for messages in batch_messages:
                    yield self._build_chat_prompt(messages, tools, chat_template_kwargs, formatter)

            return _iterate_prompts(messages)

        if isinstance(messages, list) and len(messages) > 0 and isinstance(messages[0], list):
            formatter = self._resolve_chat_formatter()

            def _list_prompts(batch_messages):
                return [ self._build_chat_prompt(messages, tools, chat_template_kwargs, formatter) for messages in batch_messages ]

            return _list_prompts(messages)

        return self._build_chat_prompt(messages, tools, chat_template_kwargs, self._resolve_chat_formatter())

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        response_format = await context.render_variable(self.config.response_format)

        if response_format is not None and response_format.type != ResponseFormatType.TEXT:
            if self.reasoning_parser is not None:
                # llama-cpp-python has no lazy-grammar primitive, so applying the constraint
                # from the first token would force the reasoning span into the response shape
                # — which makes the model skip reasoning entirely. Refuse the combo instead
                # of degrading silently.
                raise ValueError(
                    "llamacpp driver does not support reasoning_parser together with "
                    "response_format. Drop one of the two settings."
                )

            params["generation"]["grammar"] = self._build_grammar(response_format)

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
        chat_template_kwargs: Optional[Dict[str, Any]],
        formatter: Any,
    ) -> str:
        if not isinstance(messages, list):
            messages = [ messages ]

        conversation = formatter(
            messages=messages,
            **({ "tools": tools, "tool_choice": "auto" } if tools else {}),
            **(chat_template_kwargs or {}),
        )

        return conversation.prompt

    def _build_grammar(self, response_format: Any) -> LlamaGrammar:
        from llama_cpp import LlamaGrammar

        if response_format.type == ResponseFormatType.JSON_OBJECT:
            return LlamaGrammar.from_json_schema(json.dumps({ "type": "object" }))

        if response_format.type == ResponseFormatType.JSON_SCHEMA:
            return LlamaGrammar.from_json_schema(json.dumps(response_format.json_schema))

        if response_format.type == ResponseFormatType.GRAMMAR:
            return LlamaGrammar.from_string(response_format.grammar)

        raise ValueError(f"Unsupported response_format type: {response_format.type}")

    def _resolve_chat_formatter(self):
        from llama_cpp import llama_chat_format

        template  = self.chat_template or self.model.metadata.get("tokenizer.chat_template")
        eos_token = self.model.detokenize([self.model.token_eos()]).decode("utf-8", errors="ignore")
        bos_token = self.model.detokenize([self.model.token_bos()]).decode("utf-8", errors="ignore")

        if not template:
            raise ValueError("Chat template not found in model metadata; cannot format chat messages.")

        return llama_chat_format.Jinja2ChatFormatter(
            template=template,
            eos_token=eos_token,
            bos_token=bos_token,
        )

@register_model_task_driver(ModelTaskType.CHAT_COMPLETION, ModelDriverType.LLAMACPP)
class LlamaCppChatCompletionTaskDriver(LlamaCppModelTaskDriver):
    config: LlamaCppChatCompletionModelComponentConfig

    async def _run(
        self,
        action: ModelActionConfig,
        context: ComponentActionContext
    ) -> Any:
        return await LlamaCppChatCompletionTaskAction(
            self.owner,
            action,
            self.model,
            self.config.tools,
            self.config.chat_template,
            self.config.tool_call_parser,
            self.config.reasoning_parser,
        ).run(context)
