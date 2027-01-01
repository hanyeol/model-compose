from typing import Literal, Union, List, Dict, Any
from pydantic import Field, model_validator
from mindor.dsl.schema.action import TinyAsrSpeechToTextModelActionConfig
from ..common import CommonSpeechToTextModelComponentConfig
from .common import SpeechToTextModelFamily
from ....common import ModelDriverType

_DEFAULT_MODEL_REPOSITORY = "TelegramMessenger/TinyASR"

class TinyAsrSpeechToTextModelComponentConfig(CommonSpeechToTextModelComponentConfig):
    driver: Literal[ModelDriverType.CUSTOM] = Field(default=ModelDriverType.CUSTOM)
    family: Literal[SpeechToTextModelFamily.TINY_ASR]
    pack: str = Field(..., description="TinyASR language pack identifier (e.g., 'ko', 'en-ru-uk') or a path to a local .tzf.gz file.")
    threads: Union[int, str] = Field(default=2, description="Number of CPU threads used for inference.")
    offline: Union[bool, str] = Field(default=False, description="When true, require a local pack file in `pack` and skip any network fetch.")
    actions: List[TinyAsrSpeechToTextModelActionConfig] = Field(default_factory=list, description="Actions this speech-to-text component exposes to workflows.")

    @model_validator(mode="before")
    def apply_default_model(cls, values: Dict[str, Any]):
        if values.get("model") is None:
            values["model"] = _DEFAULT_MODEL_REPOSITORY
        return values
