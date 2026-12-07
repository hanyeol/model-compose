from mindor.dsl.schema.component import ModelComponentConfig, TypedDecisionModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.TYPED_DECISION, ModelDriverType.CUSTOM)
class CustomTypedDecisionTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == TypedDecisionModelFamily.KEV:
            from .kev import KevTypedDecisionTaskDriver
            return KevTypedDecisionTaskDriver(owner, daemon)

        if config.family == TypedDecisionModelFamily.NIMBLE:
            from .nimble import NimbleTypedDecisionTaskDriver
            return NimbleTypedDecisionTaskDriver(owner, daemon)

        if config.family == TypedDecisionModelFamily.LAYA:
            from .laya import LayaTypedDecisionTaskDriver
            return LayaTypedDecisionTaskDriver(owner, daemon)

        if config.family == TypedDecisionModelFamily.CLEF:
            from .clef import ClefTypedDecisionTaskDriver
            return ClefTypedDecisionTaskDriver(owner, daemon)

        if config.family == TypedDecisionModelFamily.D3:
            from .d3 import D3TypedDecisionTaskDriver
            return D3TypedDecisionTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
