from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Type, Union, Literal, Optional, Dict, List, Tuple, Set, Annotated, Any
from collections.abc import AsyncIterator
from mindor.dsl.schema.action import ModelActionConfig, HuggingfaceChatCompletionModelActionConfig
from mindor.dsl.schema.action.impl.model.tasks.chat_completion.impl.common import ResponseFormatType
from mindor.dsl.schema.component.impl.model.tasks.chat_completion.impl.huggingface import HuggingfaceChatCompletionModelComponentConfig
from mindor.dsl.schema.common.model.tool import ModelTool
from mindor.dsl.schema.component.impl.model.tasks.chat_completion.impl.common import ToolCallParserConfig, ReasoningParserConfig
from mindor.core.foundation.streaming.iterators import StreamIterator
from ...base import ModelTaskType, ModelDriverType, register_model_task_driver
from ...base import ComponentActionContext
from ...base.huggingface.language import HuggingfaceLanguageModelTaskDriver
from ..text_generation.huggingface import HuggingfaceTextGenerationTaskAction
from .common import ChatToolBuilder, ChatChoicesBuilder, ToolCallParser, ReasoningParser

if TYPE_CHECKING:
    from mindor.core.component.base import ComponentService
    from transformers import PreTrainedModel, PreTrainedTokenizer
    import torch

class HuggingfaceToolBuilder(ChatToolBuilder):
    def _build_tool(self, tool: ModelTool) -> Dict[str, Any]:
        return {
            "type": "function",
            "function": tool.model_dump(exclude_none=True),
        }

class HuggingfaceChatCompletionTaskAction(HuggingfaceTextGenerationTaskAction):
    config: HuggingfaceChatCompletionModelActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: HuggingfaceChatCompletionModelActionConfig,
        model: PreTrainedModel,
        tokenizer: PreTrainedTokenizer,
        device: torch.device,
        tools: Optional[List[ModelTool]] = None,
        chat_template: Optional[str] = None,
        tool_call_parser: Optional[ToolCallParserConfig] = None,
        reasoning_parser: Optional[ReasoningParserConfig] = None,
    ):
        super().__init__(owner, config, model, tokenizer, device)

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
            # transformers has no native structured-decoding primitive; the usual path is a
            # third-party logits processor (outlines, xgrammar, lm-format-enforcer) that we
            # don't yet wire in. Refuse rather than silently emit unconstrained output.
            raise ValueError(
                "huggingface driver does not support response_format. Use the llamacpp, "
                "vllm, or sglang driver, or drop the response_format setting."
            )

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

@register_model_task_driver(ModelTaskType.CHAT_COMPLETION, ModelDriverType.HUGGINGFACE)
class HuggingfaceChatCompletionTaskDriver(HuggingfaceLanguageModelTaskDriver):
    config: HuggingfaceChatCompletionModelComponentConfig

    def _get_model_class(self) -> Type[PreTrainedModel]:
        from transformers import AutoModelForCausalLM
        return AutoModelForCausalLM

    def _get_tokenizer_class(self) -> Type[PreTrainedTokenizer]:
        from transformers import AutoTokenizer
        return AutoTokenizer

    async def _run(
        self,
        action: ModelActionConfig,
        context: ComponentActionContext
    ) -> Any:
        return await HuggingfaceChatCompletionTaskAction(
            self.owner,
            action,
            self.model,
            self.tokenizer,
            self.device,
            self.config.tools,
            self.config.chat_template,
            self.config.tool_call_parser,
            self.config.reasoning_parser,
        ).run(context)
