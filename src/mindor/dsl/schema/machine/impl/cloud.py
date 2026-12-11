from typing import Union
from pydantic import Field
from .common import CommonMachineConfig

class CloudMachineConfig(CommonMachineConfig):
    """Shared base for cloud-managed machine configs (RunPod, Vast.ai).

    Carries the orchestrator-level knobs the base ``CloudMachine`` reads
    directly — WebSocket IPC keepalive and cloud lifecycle timeouts.
    Resource provisioning fields (API key, GPU catalog identifiers, image,
    storage) stay on the concrete subclasses so each provider owns its
    own DSL-level vocabulary.
    """
    # IPC keepalive (WebSocket)
    ping_interval: Union[str, int, float] = Field(default="30s", description="Interval between IPC WebSocket keepalive pings; '0s' disables pings.")
    ping_timeout: Union[str, int, float] = Field(default="60s", description="Maximum seconds to wait for a ping response before closing the IPC connection; '0s' disables the timeout.")

    # Lifecycle timeouts
    start_timeout: Union[str, int, float] = Field(default="30m", description="Maximum time to wait for the pod/instance to reach RUNNING and the worker to report ready.")
    stop_timeout: Union[str, int, float] = Field(default="2m", description="Maximum time to wait for the pod/instance to stop gracefully.")
    idle_timeout: Union[str, int, float] = Field(default="15m", description="Idle duration after which the pod/instance is stopped to pause GPU billing; next request resumes it.")
