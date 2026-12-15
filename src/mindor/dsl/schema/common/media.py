from typing import Any, Union
from pydantic import BaseModel, Field, model_validator

class MediaClipSpanConfig(BaseModel):
    start_time: Union[str, float, int] = Field(..., description="Clip start time (e.g. '00:00:10', '10s', 10.5).")
    end_time: Union[str, float, int] = Field(..., description="Clip end time (e.g. '00:00:20', '20s', 20.0).")

class MediaAccelerationConfig(BaseModel):
    device: str = Field(default="auto", description="Hardware acceleration device (e.g., cpu, cuda, cuda:0); \"auto\" picks the best available.")

    @model_validator(mode="before")
    def inflate_device(cls, values: Any):
        if isinstance(values, str):
            return { "device": values }
        return values
