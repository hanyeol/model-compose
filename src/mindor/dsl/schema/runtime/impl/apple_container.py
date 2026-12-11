from typing import Union, Literal, Optional
from pydantic import Field, model_validator
from mindor.dsl.schema.containers.apple_container import AppleContainerConfig
from mindor.dsl.schema.machine import MachineConfig
from .common import RuntimeType, CommonRuntimeConfig

class AppleContainerRuntimeConfig(CommonRuntimeConfig):
    type: Literal[RuntimeType.APPLE_CONTAINER]
    container: AppleContainerConfig = Field(default_factory=AppleContainerConfig, description="Apple container-level settings (image, ports, volumes, environment, etc.).")
    remote: Optional[Union[str, MachineConfig]] = Field(default=None, description="Named machine reference or inline machine configuration; when set, the container runs on that host's container subsystem.")
    start_timeout: Optional[Union[str, int, float]] = Field(default=None, description="Maximum time to wait for the container worker to connect and report ready.")
    stop_timeout: Optional[Union[str, int, float]] = Field(default=None, description="Maximum time to wait for the container to stop gracefully before being killed.")

    @model_validator(mode="after")
    def reject_unsupported_remote(self):
        if self.remote is not None:
            raise ValueError("`apple-container` runtime does not support `remote:` yet.")
        return self
