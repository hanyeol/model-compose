from __future__ import annotations
from typing import TYPE_CHECKING

from abc import ABC, abstractmethod

if TYPE_CHECKING:
    from mindor.core.component.runtime.common import ComponentRuntimeManager
    from .base import ModelTaskDriver
    from .model import ModelComponent

class ModelLoader(ABC):
    """Load/unload surface used by ``ModelLifecycleManager``.

    Decouples the manager from where the model actually lives: in the same
    process as the driver (``InProcessModelLoader``) or inside an isolated
    unit of execution (child process, container, remote host) reached over
    IPC (``IsolatedModelLoader``).
    """

    @property
    @abstractmethod
    def model_loaded(self) -> bool:
        pass

    @abstractmethod
    async def load_model(self) -> None:
        pass

    @abstractmethod
    async def unload_model(self) -> None:
        pass

class InProcessModelLoader(ModelLoader):
    """Direct passthrough to a ``ModelTaskDriver`` living in this process."""

    def __init__(self, driver: ModelTaskDriver):
        self._driver: ModelTaskDriver = driver

    @property
    def model_loaded(self) -> bool:
        return self._driver.model_loaded

    async def load_model(self) -> None:
        await self._driver.load_model()

    async def unload_model(self) -> None:
        await self._driver.unload_model()

class IsolatedModelLoader(ModelLoader):
    """IPC-backed loader for isolated runtimes.

    Load/unload ride on the component's ``ComponentRuntimeManager`` as
    control-kind IPC requests so the worker-side driver performs the real
    load/unload. The runtime manager is resolved lazily off the component
    because it is only created in ``ComponentService.setup``, after
    ``ModelComponent.__init__`` runs.
    """

    def __init__(self, component: ModelComponent):
        self._component: ModelComponent = component
        self._model_loaded: bool = False

    @property
    def model_loaded(self) -> bool:
        return self._model_loaded

    async def load_model(self) -> None:
        if self._model_loaded:
            return

        await self._runtime_manager().control({ "kind": "load" })
        self._model_loaded = True

    async def unload_model(self) -> None:
        if not self._model_loaded:
            return

        try:
            await self._runtime_manager().control({ "kind": "unload" })
        finally:
            # Treat the worker-side state as unloaded even if the control
            # request raised — the residency ledger must drop the reservation
            # so a later load attempt can request admission afresh.
            self._model_loaded = False

    def _runtime_manager(self) -> ComponentRuntimeManager:
        manager = self._component._runtime_manager

        if manager is None:
            raise RuntimeError(
                f"Component '{self._component.id}': isolated model loader used "
                f"before the runtime manager was set up"
            )

        return manager
