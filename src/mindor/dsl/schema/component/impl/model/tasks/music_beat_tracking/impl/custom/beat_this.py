from typing import Literal, Union, List
from pydantic import Field
from mindor.dsl.schema.action import BeatThisMusicBeatTrackingModelActionConfig
from ..common import CommonMusicBeatTrackingModelComponentConfig
from .common import MusicBeatTrackingModelFamily
from ....common import ModelDriverType, ModelProvider, NamedModelConfig

class BeatThisMusicBeatTrackingModelComponentConfig(CommonMusicBeatTrackingModelComponentConfig):
    driver: Literal[ModelDriverType.CUSTOM] = Field(default=ModelDriverType.CUSTOM)
    family: Literal[MusicBeatTrackingModelFamily.BEAT_THIS]
    model: NamedModelConfig = Field(..., description="Beat This! checkpoint name (e.g., final0, final1, final2, small0, small1, small2).")
    dbn: Union[bool, str] = Field(default=False, description="Whether to apply madmom DBN post-processing to refine beat and downbeat positions.")
    actions: List[BeatThisMusicBeatTrackingModelActionConfig] = Field(default_factory=list, description="Actions this music beat tracking component exposes to workflows.")

    @classmethod
    def _default_model_provider(cls) -> ModelProvider:
        return ModelProvider.NAMED

    @classmethod
    def _default_model_name(cls) -> str:
        return "final0"
