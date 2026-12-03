from enum import Enum
from typing import Annotated, Union, Optional, Dict, List, Literal, TypeAlias, Any
from pydantic import BaseModel, Field
from mindor.dsl.schema.common.model.tool import ModelTool
from ...common import CommonModelActionConfig

class ResponseFormatType(str, Enum):
    TEXT        = "text"
    JSON_OBJECT = "json_object"
    JSON_SCHEMA = "json_schema"
    GRAMMAR     = "grammar"

class TextResponseFormat(BaseModel):
    type: Literal[ResponseFormatType.TEXT] = Field(default=ResponseFormatType.TEXT)

class JsonObjectResponseFormat(BaseModel):
    type: Literal[ResponseFormatType.JSON_OBJECT] = Field(default=ResponseFormatType.JSON_OBJECT)

class JsonSchemaResponseFormat(BaseModel):
    type: Literal[ResponseFormatType.JSON_SCHEMA] = Field(default=ResponseFormatType.JSON_SCHEMA)
    schema_: Dict[str, Any] = Field(..., alias="schema", description="JSON Schema the model's output must conform to.")

    model_config = { "populate_by_name": True }  # `schema` shadows BaseModel.schema(), so accept it via alias.

class GrammarResponseFormat(BaseModel):
    type: Literal[ResponseFormatType.GRAMMAR] = Field(default=ResponseFormatType.GRAMMAR)
    grammar: str = Field(..., description="Raw GBNF grammar the model's output must conform to.")

ResponseFormat: TypeAlias = Annotated[
    Union[
        TextResponseFormat,
        JsonObjectResponseFormat,
        JsonSchemaResponseFormat,
        GrammarResponseFormat,
    ],
    Field(discriminator="type"),
]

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
    max_input_length: Optional[Union[int, str]] = Field(default=None, description="Maximum number of tokens accepted per input message.")
    max_output_length: Optional[Union[int, str]] = Field(default=None, description="Maximum number of tokens generated; unset uses the model or backend's configured limit.")
    min_output_length: Union[int, str] = Field(default=1, description="Minimum number of tokens generated before generation may stop.")
    chat_template_kwargs: Optional[Dict[str, Any]] = Field(default=None, description="Extra variables passed to the chat template (e.g. 'enable_thinking', 'reasoning_effort').")
    response_format: Optional[ResponseFormat] = Field(default=None, description="Constrain generated output to a given shape. 'text' is a no-op; 'json_object' forces any valid JSON; 'json_schema' enforces a JSON Schema; 'grammar' enforces a raw GBNF (llamacpp and vllm only).")
    batch_size: Union[int, str] = Field(default=1, description="Number of input messages processed per batch.")
    streaming: Union[bool, str] = Field(default=False, description="Whether generated tokens are emitted incrementally as they are produced.")
