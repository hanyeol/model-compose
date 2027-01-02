from typing import Literal, Union, List, Annotated, Dict, Any
from pydantic import Field, model_validator
from mindor.dsl.schema.action import GemXHumanMeshRecoveryModelActionConfig
from ....common import ModelDriverType, ModelProvider, ModelSubmoduleConfig, HuggingfaceModelConfig, LocalModelConfig
from ..common import CommonHumanMeshRecoveryModelComponentConfig
from .common import HumanMeshRecoveryModelFamily

_DEFAULT_MODEL_REPOSITORY = "nvidia/GEM-X"
_DEFAULT_MODEL_ALLOW_PATTERNS = [ "body_s240000.ckpt", "body_config.json" ]
# py-soma-x==0.3.3 ships code only; the geometry bundle lives in a separate,
# non-gated HF repo pinned to the package's asset revision.
_DEFAULT_SOMA_REPOSITORY = "nvidia/SOMA-X"
_DEFAULT_SOMA_REVISION = "v0.3.3"
# Upstream pairs GEM-X with the OpenMMLab HumanArt YOLOX archive for person
# detection. The archive contains `end2end.onnx`, located by pattern at load
# time rather than by filename.
_DEFAULT_PERSON_DETECTOR_URL = "https://download.openmmlab.com/mmpose/v1/projects/rtmposev1/onnx_sdk/yolox_x_8xb8-300e_humanart-a39d44ed.zip"

GemXHumanMeshRecoveryModelConfig = Annotated[
    Union[
        HuggingfaceModelConfig,
        LocalModelConfig,
    ],
    Field(discriminator="provider")
]

class GemXHumanMeshRecoveryModelComponentConfig(CommonHumanMeshRecoveryModelComponentConfig):
    driver: Literal[ModelDriverType.CUSTOM] = Field(default=ModelDriverType.CUSTOM)
    family: Literal[HumanMeshRecoveryModelFamily.GEM_X]
    model: GemXHumanMeshRecoveryModelConfig = Field(..., description="GEM-X body pose checkpoint bundle — a HuggingFace repo ID or a local directory.")
    soma: ModelSubmoduleConfig = Field(..., description="SOMA 0.3.3 geometry asset bundle — defaults to the nvidia/SOMA-X HuggingFace repo pinned to the v0.3.3 revision.")
    person_detector: ModelSubmoduleConfig = Field(..., description="YOLOX person detector ONNX bundle — defaults to the OpenMMLab HumanArt release archive.")
    actions: List[GemXHumanMeshRecoveryModelActionConfig] = Field(default_factory=list, description="Actions this human-mesh-recovery component exposes to workflows.")

    @model_validator(mode="before")
    def inflate_model(cls, values: Dict[str, Any]):
        if values.get("model") is None:
            values["model"] = {
                "provider": ModelProvider.HUGGINGFACE,
                "repository": _DEFAULT_MODEL_REPOSITORY,
                "allow_patterns": _DEFAULT_MODEL_ALLOW_PATTERNS,
            }
        return values

    @model_validator(mode="before")
    def apply_default_soma(cls, values: Dict[str, Any]):
        if values.get("soma") is None:
            values["soma"] = {
                "model": {
                    "provider": ModelProvider.HUGGINGFACE,
                    "repository": _DEFAULT_SOMA_REPOSITORY,
                    "revision": _DEFAULT_SOMA_REVISION,
                },
            }
        return values

    @model_validator(mode="before")
    def apply_default_person_detector(cls, values: Dict[str, Any]):
        if values.get("person_detector") is None:
            values["person_detector"] = {
                "model": {
                    "provider": ModelProvider.LOCAL,
                    "url": _DEFAULT_PERSON_DETECTOR_URL,
                    "bundled": True,
                },
            }
        return values
