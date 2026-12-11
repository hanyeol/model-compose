from typing import Union, Literal, Optional
from pydantic import Field, model_validator
from mindor.dsl.schema.containers.docker import DockerContainerConfig
from mindor.dsl.schema.machine import MachineConfig
from .common import RuntimeType, CommonRuntimeConfig

class DockerRuntimeConfig(CommonRuntimeConfig):
    type: Literal[RuntimeType.DOCKER]
    container: DockerContainerConfig = Field(default_factory=DockerContainerConfig, description="Docker container-level settings (image, ports, volumes, environment, etc.).")
    remote: Optional[Union[str, MachineConfig]] = Field(default=None, description="Named machine reference or inline machine configuration; when set, the container runs on that host's docker daemon.")
    start_timeout: Optional[Union[str, int, float]] = Field(default=None, description="Maximum time to wait for the container worker to connect and report ready.")
    stop_timeout: Optional[Union[str, int, float]] = Field(default=None, description="Maximum time to wait for the container to stop gracefully before being killed.")

    @model_validator(mode="after")
    def reject_unsupported_remote(self):
        if self.remote is not None:
            raise ValueError("`docker` runtime does not support `remote:` yet.")
        return self
