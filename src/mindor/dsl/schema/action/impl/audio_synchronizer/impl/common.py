from typing import Union, List, Optional
from pydantic import Field
from ...common import CommonActionConfig

class CommonAudioSynchronizerActionConfig(CommonActionConfig):
    sources: Union[str, List[str]] = Field(..., description="Media sources to align against each other; the first source is the reference.")
    sample_rate: Union[int, str] = Field(default=8000, description="Target mono PCM sample rate used for analysis.")
    window_length: Optional[Union[float, int, str]] = Field(default=None, description="Length of each correlation window; when omitted, the entire source is treated as a single window.")
    step_length: Union[float, int, str] = Field(default="1s", description="Distance between successive correlation windows.")
    min_segment_duration: Union[float, int, str] = Field(default="10s", description="Minimum duration a sustained offset must cover to be reported as a segment; shorter runs are dropped.")
    max_offset: Optional[Union[float, int, str]] = Field(default=None, description="Maximum absolute offset searched between reference and signal; when omitted, the full signal is scanned.")
    offset_tolerance: Union[float, int, str] = Field(default="0.1s", description="Deviations within this gap are treated as the same offset when clustering window votes.")
    min_peak_ratio: Union[float, str] = Field(default=4.5, description="Minimum peak-to-standard-deviation ratio of a window's correlation score for it to be accepted.")
    merge_gap: Union[float, int, str] = Field(default="2s", description="Adjacent accepted windows separated by no more than this gap are merged into one segment.")
    batch_size: Optional[Union[int, str]] = Field(default=None, description="Number of source pairs decoded in parallel.")
