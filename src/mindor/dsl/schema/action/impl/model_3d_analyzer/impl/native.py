from typing import Union, Annotated
from pydantic import Field
from .common import (
    Model3DAnalyzerMassCenterActionConfig,
    Model3DAnalyzerBoundsActionConfig,
    Model3DAnalyzerVolumeActionConfig,
    Model3DAnalyzerSurfaceAreaActionConfig,
    Model3DAnalyzerTopologyActionConfig,
    Model3DAnalyzerConnectedComponentsActionConfig,
    Model3DAnalyzerConvexHullActionConfig,
    Model3DAnalyzerOrientedBoundingBoxActionConfig,
    Model3DAnalyzerInertiaActionConfig,
    Model3DAnalyzerMeshQualityActionConfig,
    Model3DAnalyzerHoleDetectionActionConfig,
    Model3DAnalyzerPrincipalAxesActionConfig,
    Model3DAnalyzerCurvatureActionConfig,
    Model3DAnalyzerPointDensityActionConfig,
    Model3DAnalyzerColorStatsActionConfig,
)

NativeModel3DAnalyzerActionConfig = Annotated[
    Union[
        Model3DAnalyzerMassCenterActionConfig,
        Model3DAnalyzerBoundsActionConfig,
        Model3DAnalyzerVolumeActionConfig,
        Model3DAnalyzerSurfaceAreaActionConfig,
        Model3DAnalyzerTopologyActionConfig,
        Model3DAnalyzerConnectedComponentsActionConfig,
        Model3DAnalyzerConvexHullActionConfig,
        Model3DAnalyzerOrientedBoundingBoxActionConfig,
        Model3DAnalyzerInertiaActionConfig,
        Model3DAnalyzerMeshQualityActionConfig,
        Model3DAnalyzerHoleDetectionActionConfig,
        Model3DAnalyzerPrincipalAxesActionConfig,
        Model3DAnalyzerCurvatureActionConfig,
        Model3DAnalyzerPointDensityActionConfig,
        Model3DAnalyzerColorStatsActionConfig,
    ],
    Field(discriminator="metric")
]
