from typing import Any, Union
from enum import Enum
from pydantic import BaseModel, Field
from pydantic import field_validator, model_validator
from mindor.dsl.schema.machine import MachineConfig
from .types import RuntimeType

class RuntimeRestartPolicy(str, Enum):
    NO         = "no"
    ON_FAILURE = "on-failure"
    ALWAYS     = "always"

class RuntimeRestartBackoff(str, Enum):
    FIXED       = "fixed"
    EXPONENTIAL = "exponential"

class RuntimeRestartConfig(BaseModel):
    policy: RuntimeRestartPolicy = Field(default=RuntimeRestartPolicy.ON_FAILURE, description="When to restart the worker after it exits.")
    max_attempt_count: int = Field(default=5, description="Total number of restart attempts within `window` before giving up; 0 means unlimited.")
    window: Union[str, float] = Field(default="10m", description="Window over which attempts are counted; the counter resets when the window elapses.")
    delay: Union[str, float] = Field(default="2s", description="Base delay before a restart attempt, as a duration string or seconds.")
    backoff: RuntimeRestartBackoff = Field(default=RuntimeRestartBackoff.EXPONENTIAL, description="Growth pattern applied to the restart delay across attempts.")
    max_delay: Union[str, float] = Field(default="60s", description="Upper bound applied to the restart delay after backoff.")

    @field_validator("max_attempt_count")
    def validate_max_attempt_count(cls, value):
        if value < 0:
            raise ValueError("'max_attempt_count' must be at least 0")
        return value

class RemoteTransportConfig(BaseModel):
    """Transport-level settings for reaching a machine over the wire.

    The ``machine`` field carries the location (either a named reference
    into the top-level ``machines:`` block, or an inline anonymous machine
    configuration). The remaining fields describe how to use the connection
    once it is up — timeouts and keepalive cadence.
    """
    machine: Union[str, MachineConfig] = Field(..., description="Named machine reference or inline machine configuration.")
    connect_timeout: float = Field(default=10.0, description="Seconds to wait for the transport handshake before failing.")
    keepalive_interval: float = Field(default=30.0, description="Seconds between transport keepalive probes; 0 disables.")

    @model_validator(mode="before")
    @classmethod
    def inflate_machine(cls, values: Any) -> Any:
        if isinstance(values, str):
            return { "machine": values }
        return values

class CommonRuntimeConfig(BaseModel):
    type: RuntimeType = Field(..., description="Type of runtime.")
    restart: RuntimeRestartConfig = Field(default_factory=RuntimeRestartConfig, description="Policy applied when the worker exits.")
    heartbeat_interval: Union[str, float] = Field(default="15s", description="Interval at which the controller sends IPC heartbeats to the worker; 0 disables.")
    heartbeat_timeout: Union[str, float] = Field(default="60s", description="Idle duration after which the worker treats the controller as dead and self-terminates; 0 disables.")

    @field_validator("restart", mode="before")
    def normalize_restart(cls, value):
        if isinstance(value, str):
            return { "policy": value }
        return value
