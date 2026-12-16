from typing import Union, Optional, List
from pydantic import Field
from ...common import CommonActionConfig

class CommonMusicRendererActionConfig(CommonActionConfig):
    score: Union[List[str], str] = Field(..., description="MIDI score, or list of scores, as path, upload stream, or raw bytes.")
    instrument: Optional[str] = Field(default=None, description="ID of the instrument to use; defaults to the first one declared on the component.")
    sample_rate: Union[int, str] = Field(default=44100, description="Output sample rate in Hz (e.g., 44100, 48000).")
    channels: Union[int, str] = Field(default=2, description="Output channel count (1 for mono, 2 for stereo).")
    gain: Union[float, str] = Field(default=0.5, description="Master gain applied to the synthesized audio.")
    tail: Union[str, float] = Field(default="2s", description="Silence tail rendered after the last MIDI event, as a duration string or seconds.")
    batch_size: Optional[Union[int, str]] = Field(default=None, description="Number of MIDI scores rendered per batch.")
