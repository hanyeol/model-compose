from typing import Union, Optional, List
from pydantic import BaseModel, Field
from .common import CommonActionConfig

class ImageSimilarityRegionConfig(BaseModel):
    name: Optional[str] = Field(default=None, description="Human-readable label for this region; derived from position and color when omitted.")
    polygon: List[List[Union[int, float]]] = Field(..., description="Closed polygon vertices [[x, y], ...] in reference-image pixel coordinates.")
    part_colors: List[str] = Field(default_factory=list, description="Hex colors sampled inside the part; empty to score the whole polygon area.")
    other_colors: List[str] = Field(default_factory=list, description="Hex colors sampled outside the part (background, neighbors).")
    blur: Union[float, str] = Field(default=6.0, description="Gaussian blur radius in pixels applied before color comparison.")

class ImageSimilarityAnalyzerActionConfig(CommonActionConfig):
    image: Union[str, List[str]] = Field(..., description="Current image whose similarity to the reference is measured.")
    reference: Union[str, List[str]] = Field(..., description="Reference image the current image is scored against.")
    image_depth: Optional[Union[str, List[str]]] = Field(default=None, description="Depth map of the current image (PIL L-mode); pair with reference_depth to enable depth comparison.")
    reference_depth: Optional[Union[str, List[str]]] = Field(default=None, description="Depth map of the reference image (PIL L-mode); pair with image_depth to enable depth comparison.")
    regions: Optional[Union[List[Union[ImageSimilarityRegionConfig, str]], str]] = Field(default=None, description="Manual regions of interest; omit to auto-segment the reference.")
    align: Union[bool, str] = Field(default=False, description="Whether to globally align the image to the reference before scoring.")
    goal_score: Union[int, str] = Field(default=90, description="Region score at which a region is flagged as passing (0-100).")
    min_region_area: Optional[Union[int, str]] = Field(default=None, description="Drop auto-regions smaller than this area in reference-image pixels.")
    max_region_count: Optional[Union[int, str]] = Field(default=None, description="Keep only the largest auto-regions up to this count.")
    return_mask: Union[bool, str] = Field(default=False, description="Whether to include per-region masks in the output.")
    return_hotspots: Union[bool, str] = Field(default=False, description="Whether to include the region-independent color-difference ranking.")
    max_hotspot_count: Union[int, str] = Field(default=10, description="Maximum number of hotspots returned when return_hotspots is true.")
    return_chart: Union[bool, str] = Field(default=False, description="Whether to attach chart images (score overlay, hotspot heatmap, depth heatmap) for visual inspection.")
