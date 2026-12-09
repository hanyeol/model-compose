from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any
from mindor.dsl.schema.component import ComponentConfig
from mindor.core.component.base import ComponentGlobalConfigs
from mindor.core.component.runtime.common import ComponentRuntimeProxy
from mindor.core.runtime.manager import RuntimeManager

class CommonMachineBackend(RuntimeManager, ABC):
    """Machine-side strategy: encapsulates one cloud-managed location's
    lifecycle, IPC transport, and proxy, used by Runtime (isolation-axis)
    managers to compose runtime × machine behavior.

    The isolation-side Runtime manager drives when to ``setup`` / ``launch``
    / ``shutdown`` / ``teardown``; the backend decides how. Siblings of the
    SSH-case ``SshRuntimeTransport`` but at the component layer — carries
    worker identity and configs so it can mint workers inside the
    provisioned machine without the Runtime manager knowing machine
    specifics.

    Inherits ``_upload_mindor_source`` and ``_get_mindor_upload_server_script``
    from ``RuntimeManager`` — the cloud-managed bootstrap path ships the
    host's mindor source into the machine after provisioning.
    """
    def __init__(
        self,
        worker_id: str,
        component_config: ComponentConfig,
        global_configs: ComponentGlobalConfigs,
    ):
        self.worker_id: str = worker_id
        self.component_config: ComponentConfig = component_config
        self.global_configs: ComponentGlobalConfigs = global_configs

    @abstractmethod
    async def launch(self) -> Any:
        """Bring the machine up and open an IPC channel to the worker inside.
        Returns the channel to the caller for proxy wrapping. Called at the
        host-side Runtime manager's ``_launch``."""

    @abstractmethod
    async def shutdown(self, channel: Any) -> None:
        """Close the channel and stop the machine (billing off, state kept
        for the next ``launch``). Counterpart to ``launch``."""

    @abstractmethod
    def create_proxy(self, channel: Any) -> ComponentRuntimeProxy:
        """Wrap ``channel`` in the backend-specific proxy with the
        backend's own session timeouts applied."""
