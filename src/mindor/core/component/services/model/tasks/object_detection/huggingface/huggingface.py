from mindor.dsl.schema.component import HuggingfaceObjectDetectionModelArchitecture
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.OBJECT_DETECTION, ModelDriverType.HUGGINGFACE)
class HuggingfaceObjectDetectionTaskDriver:
    """Architecture dispatcher for the HuggingFace object-detection driver.

    Grounding DINO diverges from the OWL family in both text-input format and
    post-processing (span-argmax label recovery), so it gets its own driver.
    OWLv2 and OWLViT share the open-vocabulary pipeline and are handled by a
    single driver that picks the model/processor class internally.
    """

    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.architecture == HuggingfaceObjectDetectionModelArchitecture.GROUNDING_DINO:
            from .architectures.grounding_dino import GroundingDinoHuggingfaceObjectDetectionTaskDriver
            return GroundingDinoHuggingfaceObjectDetectionTaskDriver(owner, daemon)

        from .architectures.owl import OwlHuggingfaceObjectDetectionTaskDriver
        return OwlHuggingfaceObjectDetectionTaskDriver(owner, daemon)
