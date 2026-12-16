from typing import Literal
from enum import Enum
from pydantic import BaseModel, Field
from ...common import CommonComponentConfig, ComponentType

class MusicRendererDriverType(str, Enum):
    SFIZZ = "sfizz"

class CommonMusicRendererInstrumentConfig(BaseModel):
    id: str = Field(..., description="Identifier referenced by actions when selecting this instrument.")

class CommonMusicRendererComponentConfig(CommonComponentConfig):
    type: Literal[ComponentType.MUSIC_RENDERER]
    driver: MusicRendererDriverType = Field(..., description="Backend implementation used for MIDI synthesis.")
