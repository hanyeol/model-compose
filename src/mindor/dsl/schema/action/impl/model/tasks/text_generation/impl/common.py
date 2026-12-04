from enum import Enum
from typing import Annotated, Union, Optional, Dict, List, Literal, TypeAlias, Any
from pydantic import BaseModel, Field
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
    grammar: str = Field(..., description="Backend-native grammar; dialect depends on the driver and is not portable. Prefer 'json_schema' for portability.")

ResponseFormat: TypeAlias = Annotated[
    Union[
        TextResponseFormat,
        JsonObjectResponseFormat,
        JsonSchemaResponseFormat,
        GrammarResponseFormat,
    ],
    Field(discriminator="type"),
]

class TextGenerationParamsConfig(BaseModel):
    do_sample: bool = Field(default=True, description="Whether sampling is used to produce diverse outputs.")
    temperature: Union[float, str] = Field(default=0.7, description="Sampling temperature; higher values produce more random outputs.")
    top_k: Union[int, str] = Field(default=50, description="Top-K sampling cutoff; restricts sampling to the K most likely tokens.")
    top_p: Union[float, str] = Field(default=0.9, description="Nucleus (top-p) sampling threshold, from 0.0 to 1.0.")
    min_p: Optional[Union[float, str]] = Field(default=None, description="Minimum token-probability cutoff relative to the most likely token, from 0.0 to 1.0.")
    num_beams: Union[int, str] = Field(default=1, description="Number of beams used in beam search.")
    length_penalty: Union[float, str] = Field(default=1.0, description="Length penalty applied during beam search.")
    early_stopping: bool = Field(default=True, description="Whether beam search stops once all beams finish generating.")

class CommonTextGenerationModelActionConfig(CommonModelActionConfig):
    prompt: Union[str, List[str]] = Field(..., description="Input prompt or prompts the model generates text from.")
    max_input_length: Optional[Union[int, str]] = Field(default=None, description="Maximum number of tokens accepted per input prompt.")
    max_output_length: Optional[Union[int, str]] = Field(default=None, description="Maximum number of tokens generated; unset uses the model or backend's configured limit.")
    min_output_length: Union[int, str] = Field(default=1, description="Minimum number of tokens generated before generation may stop.")
    response_format: Optional[ResponseFormat] = Field(default=None, description="Constrain generated output to a given shape. 'text' is a no-op; 'json_object' forces any valid JSON; 'json_schema' enforces a JSON Schema; 'grammar' enforces a raw GBNF.")
    batch_size: Union[int, str] = Field(default=1, description="Number of input prompts processed per batch.")
    streaming: Union[bool, str] = Field(default=False, description="Whether generated tokens are emitted incrementally as they are produced.")
