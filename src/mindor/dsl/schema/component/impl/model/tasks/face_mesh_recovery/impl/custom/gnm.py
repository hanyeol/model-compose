from typing import Literal, List, Dict, Any
from enum import Enum
from pydantic import Field, model_validator
from mindor.dsl.schema.action import GNMFaceMeshRecoveryModelActionConfig
from ....common import ModelDriverType, ModelProvider, LocalModelConfig
from ..common import CommonFaceMeshRecoveryModelComponentConfig
from .common import FaceMeshRecoveryModelFamily

class GNMLandmarkPreset(str, Enum):
    EDGE_XXS  = "edge-xxs"
    VIT_LARGE = "vit-large"

class GNMMeshPreset(str, Enum):
    VIT_LARGE = "vit-large"

class GNMLocalModelConfig(LocalModelConfig):
    def _cache_subdir(self) -> str:
        return "gnm/prediction"

    def _resolve_model_cache_dir(self) -> str:
        # User-set path wins (with `~` expanded against the current worker's
        # home — the config travels unchanged across hosts); otherwise fall
        # back to model-compose's shared cache root under `_cache_subdir`.
        import os
        from mindor.core.foundation.model_cache import model_cache_dir

        if self.path:
            return os.path.expanduser(self.path)
        return os.path.join(model_cache_dir(), self._cache_subdir())

    @model_validator(mode="after")
    def validate_path_or_url(self):
        # Parent requires path or url; GNM has a built-in downloader and uses
        # this config solely to expose an optional cache directory, so both
        # being empty is a valid state (driver falls back to the shared cache
        # root under `_cache_subdir`).
        return self

class GNMFaceMeshRecoveryModelComponentConfig(CommonFaceMeshRecoveryModelComponentConfig):
    driver: Literal[ModelDriverType.CUSTOM] = Field(default=ModelDriverType.CUSTOM)
    family: Literal[FaceMeshRecoveryModelFamily.GNM]
    model: GNMLocalModelConfig = Field(..., description="Local directory used as GNM's checkpoint cache; omit to use model-compose's shared cache root under `gnm/prediction/`.")
    landmark_preset: GNMLandmarkPreset = Field(default=GNMLandmarkPreset.VIT_LARGE, description="GLR variant used for dense facial landmark prediction.")
    mesh_preset: GNMMeshPreset = Field(default=GNMMeshPreset.VIT_LARGE, description="GMR variant used for mesh parameter regression.")
    actions: List[GNMFaceMeshRecoveryModelActionConfig] = Field(default_factory=list, description="Actions this face-mesh-recovery component exposes to workflows.")

    @model_validator(mode="before")
    def apply_default_model(cls, values: Dict[str, Any]):
        # Guarantee a model instance so driver code can call `_cache_subdir()`
        # unconditionally; an empty LocalModelConfig means "no user override,
        # use the shared cache root".
        if isinstance(values, dict) and values.get("model") is None:
            values["model"] = { "provider": ModelProvider.LOCAL }
        return values
