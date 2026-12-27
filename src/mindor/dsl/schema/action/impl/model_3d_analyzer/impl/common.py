from typing import Union, Literal, Optional, List
from enum import Enum
from pydantic import Field
from ...common import CommonActionConfig

class Model3DAnalyzerMetric(str, Enum):
    MASS_CENTER           = "mass-center"
    BOUNDS                = "bounds"
    VOLUME                = "volume"
    SURFACE_AREA          = "surface-area"
    TOPOLOGY              = "topology"
    CONNECTED_COMPONENTS  = "connected-components"
    CONVEX_HULL           = "convex-hull"
    ORIENTED_BOUNDING_BOX = "oriented-bounding-box"
    INERTIA               = "inertia"
    MESH_QUALITY          = "mesh-quality"
    HOLE_DETECTION        = "hole-detection"
    PRINCIPAL_AXES        = "principal-axes"
    CURVATURE             = "curvature"
    POINT_DENSITY         = "point-density"
    COLOR_STATS           = "color-stats"

class CommonModel3DAnalyzerActionConfig(CommonActionConfig):
    metric: Model3DAnalyzerMetric = Field(..., description="Kind of measurement performed on the 3D model.")
    model_3d: Union[str, List[str]] = Field(..., description="3D model source or list of sources to analyze.")
    batch_size: Optional[Union[int, str]] = Field(default=None, description="Number of input models processed per batch.")

class Model3DAnalyzerMassCenterActionConfig(CommonModel3DAnalyzerActionConfig):
    metric: Literal[Model3DAnalyzerMetric.MASS_CENTER]

class Model3DAnalyzerBoundsActionConfig(CommonModel3DAnalyzerActionConfig):
    metric: Literal[Model3DAnalyzerMetric.BOUNDS]

class Model3DAnalyzerVolumeActionConfig(CommonModel3DAnalyzerActionConfig):
    metric: Literal[Model3DAnalyzerMetric.VOLUME]

class Model3DAnalyzerSurfaceAreaActionConfig(CommonModel3DAnalyzerActionConfig):
    metric: Literal[Model3DAnalyzerMetric.SURFACE_AREA]

class Model3DAnalyzerTopologyActionConfig(CommonModel3DAnalyzerActionConfig):
    metric: Literal[Model3DAnalyzerMetric.TOPOLOGY]

class Model3DAnalyzerConnectedComponentsActionConfig(CommonModel3DAnalyzerActionConfig):
    metric: Literal[Model3DAnalyzerMetric.CONNECTED_COMPONENTS]

class Model3DAnalyzerConvexHullActionConfig(CommonModel3DAnalyzerActionConfig):
    metric: Literal[Model3DAnalyzerMetric.CONVEX_HULL]

class Model3DAnalyzerOrientedBoundingBoxActionConfig(CommonModel3DAnalyzerActionConfig):
    metric: Literal[Model3DAnalyzerMetric.ORIENTED_BOUNDING_BOX]

class Model3DAnalyzerInertiaActionConfig(CommonModel3DAnalyzerActionConfig):
    metric: Literal[Model3DAnalyzerMetric.INERTIA]

class Model3DAnalyzerMeshQualityActionConfig(CommonModel3DAnalyzerActionConfig):
    metric: Literal[Model3DAnalyzerMetric.MESH_QUALITY]

class Model3DAnalyzerHoleDetectionActionConfig(CommonModel3DAnalyzerActionConfig):
    metric: Literal[Model3DAnalyzerMetric.HOLE_DETECTION]

class Model3DAnalyzerPrincipalAxesActionConfig(CommonModel3DAnalyzerActionConfig):
    metric: Literal[Model3DAnalyzerMetric.PRINCIPAL_AXES]

class Model3DAnalyzerCurvatureActionConfig(CommonModel3DAnalyzerActionConfig):
    metric: Literal[Model3DAnalyzerMetric.CURVATURE]
    radius: Optional[Union[float, str]] = Field(default=None, description="Neighborhood radius for discrete curvature integration; defaults to 1% of the bounding-box diagonal.")

class Model3DAnalyzerPointDensityActionConfig(CommonModel3DAnalyzerActionConfig):
    metric: Literal[Model3DAnalyzerMetric.POINT_DENSITY]
    k: Union[int, str] = Field(default=1, description="Number of nearest neighbors (excluding the point itself) used to estimate local density.")

class Model3DAnalyzerColorStatsActionConfig(CommonModel3DAnalyzerActionConfig):
    metric: Literal[Model3DAnalyzerMetric.COLOR_STATS]
