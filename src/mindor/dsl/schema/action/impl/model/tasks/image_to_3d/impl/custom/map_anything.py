from typing import Union, Optional
from enum import Enum
from pydantic import Field
from ..common import CommonImageTo3DParamsConfig, CommonImageTo3DModelActionConfig

class MapAnythingAmpDtype(str, Enum):
    BF16 = "bf16"
    FP16 = "fp16"
    FP32 = "fp32"

class MapAnythingResizeMode(str, Enum):
    FIXED_MAPPING = "fixed_mapping"
    LONGEST_SIDE  = "longest_side"
    SQUARE        = "square"
    FIXED_SIZE    = "fixed_size"

class MapAnythingImageTo3DParamsConfig(CommonImageTo3DParamsConfig):
    resize_mode: Union[MapAnythingResizeMode, str] = Field(default=MapAnythingResizeMode.FIXED_MAPPING, description="Preprocessing resize strategy for the input images.")
    resolution_set: Union[int, str] = Field(default=518, description="Fixed-mapping resolution (518 or 512); patch-aligned by the preprocessor.")
    size: Optional[Union[int, str]] = Field(default=None, description="Target size for longest_side/square/fixed_size modes; ignored for fixed_mapping.")
    use_amp: Union[bool, str] = Field(default=True, description="Use automatic mixed precision during inference.")
    amp_dtype: Union[MapAnythingAmpDtype, str] = Field(default=MapAnythingAmpDtype.BF16, description="Mixed precision dtype; bf16 falls back to fp16 when unsupported.")
    memory_efficient_inference: Union[bool, str] = Field(default=True, description="Trade speed for peak VRAM in the dense prediction heads.")
    minibatch_size: Optional[Union[int, str]] = Field(default=None, description="Fixed minibatch size for memory-efficient inference; `null` picks adaptively from available GPU memory.")
    apply_mask: Union[bool, str] = Field(default=True, description="Apply the non-ambiguous mask to the returned points and depth.")
    mask_edges: Union[bool, str] = Field(default=True, description="Further mask out depth/normal discontinuities at surface edges.")
    edge_normal_threshold: Union[float, str] = Field(default=5.0, description="Normal-edge detection tolerance.")
    edge_depth_threshold: Union[float, str] = Field(default=0.03, description="Depth-edge detection relative tolerance.")
    apply_confidence_mask: Union[bool, str] = Field(default=False, description="Drop the lowest-confidence percentile of points before fusion.")
    confidence_percentile: Union[float, str] = Field(default=10.0, description="Bottom percentile removed when `apply_confidence_mask` is enabled.")
    use_multiview_confidence: Union[bool, str] = Field(default=False, description="Replace learned confidence with multi-view depth consistency (extra memory/compute).")

class MapAnythingImageTo3DModelActionConfig(CommonImageTo3DModelActionConfig):
    return_points: Union[bool, str] = Field(default=True, description="Include the fused world-frame point cloud `.ply` in the result.")
    return_cameras: Union[bool, str] = Field(default=True, description="Include per-view camera intrinsics and cam2world poses as JSON.")
    return_depth: Union[bool, str] = Field(default=False, description="Include per-view Z-depth maps as PNG images.")
    return_confidence: Union[bool, str] = Field(default=False, description="Include per-view confidence maps as PNG images.")
    params: MapAnythingImageTo3DParamsConfig = Field(default_factory=MapAnythingImageTo3DParamsConfig, description="MapAnything inference parameters.")
