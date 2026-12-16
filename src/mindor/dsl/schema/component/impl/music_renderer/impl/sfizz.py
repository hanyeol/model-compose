from __future__ import annotations

from typing import Literal, List
from pydantic import Field, model_validator
from mindor.dsl.schema.action import SfizzMusicRendererActionConfig
from .common import (
    CommonMusicRendererComponentConfig,
    CommonMusicRendererInstrumentConfig,
    MusicRendererDriverType,
)

class SfizzMusicRendererInstrumentConfig(CommonMusicRendererInstrumentConfig):
    path: str = Field(..., description="Path to the SFZ file (.sfz) describing this instrument.")

class SfizzMusicRendererComponentConfig(CommonMusicRendererComponentConfig):
    driver: Literal[MusicRendererDriverType.SFIZZ]
    instruments: List[SfizzMusicRendererInstrumentConfig] = Field(..., description="SFZ instruments loaded lazily and cached by id.")
    actions: List[SfizzMusicRendererActionConfig] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_instruments(self) -> SfizzMusicRendererComponentConfig:
        if not self.instruments:
            raise ValueError("At least one instrument must be declared.")

        ids = [ instrument.id for instrument in self.instruments ]
        duplicates = { instrument_id for instrument_id in ids if ids.count(instrument_id) > 1 }

        if duplicates:
            raise ValueError(f"Duplicate instrument ids: {sorted(duplicates)}")

        return self
