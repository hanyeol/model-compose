from typing import Union, Optional, Dict, List, TypeAlias, Any
from pydantic import BaseModel, Field
from mindor.dsl.schema.common.model.tool import ModelTool
from ...common import CommonModelActionConfig
from ...text_generation.impl.common import ResponseFormat, TextResponseFormat

class ChatMessage(BaseModel):
    role: str = Field(..., description="Role of the message sender (e.g., user, assistant, system, tool).")
    content: Optional[Any] = Field(default=None, description="Content of the chat message.")

    model_config = { "extra": "allow" }

class ToolCall(BaseModel):
    id: str = Field(..., description="Identifier of this tool call, echoed back in the tool response.")
    name: str = Field(..., description="Name of the tool the model wants to invoke.")
    arguments: Union[str, Dict[str, Any]] = Field(default_factory=dict, description="Arguments passed to the tool, either as a JSON string or a decoded object.")

class ChatCompletionMessage(ChatMessage):
    tool_calls: Optional[List[ToolCall]] = Field(default=None, description="Tool calls requested by the model on this message.")

InputMessage: TypeAlias = Union[ChatMessage, Dict[str, Any]]

class CommonChatCompletionModelActionConfig(CommonModelActionConfig):
    messages: Union[InputMessage, List[InputMessage], List[List[InputMessage]]] = Field(..., description="Input chat messages the model generates a response for.")
    tools: Optional[Union[List[str], List[ModelTool]]] = Field(default=None, description="Tools the model may call during this action.")
    chat_template_kwargs: Optional[Dict[str, Any]] = Field(default=None, description="Extra variables passed to the chat template (e.g. 'enable_thinking', 'reasoning_effort').")
    reasoning: Optional[Union[bool, str]] = Field(default=None, description="Whether the component's reasoning_parser runs on this action's output; omit to use the component setting.")
    max_input_length: Optional[Union[int, str]] = Field(default=None, description="Maximum number of tokens accepted per input message.")
    max_output_length: Optional[Union[int, str]] = Field(default=None, description="Maximum number of tokens generated; unset uses the model or backend's configured limit.")
    min_output_length: Union[int, str] = Field(default=1, description="Minimum number of tokens generated before generation may stop.")
    response_format: ResponseFormat = Field(default_factory=TextResponseFormat, description="Constrain generated output to a given shape. 'text' is a no-op; 'json-object' forces any valid JSON; 'json-schema' enforces a JSON Schema; 'grammar' enforces a raw GBNF (llamacpp and vllm only).")
    batch_size: Union[int, str] = Field(default=1, description="Number of input messages processed per batch.")
    streaming: Union[bool, str] = Field(default=False, description="Whether generated tokens are emitted incrementally as they are produced.")
