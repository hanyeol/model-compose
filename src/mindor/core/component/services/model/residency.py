from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Dict, List, Set, Optional, Literal, Tuple
from dataclasses import dataclass, field
from mindor.dsl.schema.component.impl.model.tasks.common import OnDemandPriority
from mindor.core.controller.errors import InsufficientMemoryError
import asyncio

if TYPE_CHECKING:
    from mindor.core.component.services.model.model import ModelComponent

ResidencyState = Literal[ "pending", "active" ]

@dataclass(frozen=True)
class ModelDemands:
    vram_bytes: int
    ram_bytes: Optional[int] = None

@dataclass
class DeviceMemoryInfo:
    device: str
    total_bytes: int = 0      # Hardware total (torch.cuda query or user-configured)
    reserved_bytes: int = 0   # Residency ledger total (sum of registered components' demands.vram)
    allocated_bytes: int = 0  # Measured (meaningful only when torch.cuda is available)
    free_bytes: int = 0       # total_bytes - reserved_bytes

@dataclass
class ResidencyEntry:
    component_id: str
    device: str
    vram_bytes: int
    state: ResidencyState

# priority_key = (-priority_rank, enqueue_time): sorts HIGH first, FIFO within priority.
# compare=False on the other fields keeps dataclass ordering tied to priority_key only.
@dataclass(order=True)
class PendingRequest:
    priority_key: Tuple[int, float]
    requester_id: str = field(compare=False)
    required_bytes: int = field(compare=False)
    device: str = field(compare=False)
    future: asyncio.Future = field(compare=False)

class ModelResidencyManager:
    def __init__(self):
        self._components: Dict[str, ModelComponent] = {}
        self._residency_ledger: Dict[str, ResidencyEntry] = {}
        self._cooldown_history: Dict[str, float] = {}
        self._pending_requests: List[PendingRequest] = []
        self._preloading: Set[str] = set()
        self._residency_lock: asyncio.Lock = asyncio.Lock()
        self._state_events: Dict[str, asyncio.Event] = {}

    def register(self, component: ModelComponent) -> None:
        raise NotImplementedError

    def unregister(self, component_id: str) -> None:
        raise NotImplementedError

    async def request_residency(
        self,
        component: ModelComponent,
        demands: ModelDemands,
        device: str,
        priority: OnDemandPriority,
    ) -> None:
        raise NotImplementedError

    def confirm_residency(self, component_id: str) -> None:
        raise NotImplementedError

    def release_residency(self, component_id: str) -> None:
        raise NotImplementedError

    async def force_evict_all(self, component: ModelComponent, device: str) -> None:
        raise NotImplementedError

    def set_preloading(self, component_id: str) -> None:
        raise NotImplementedError

    def clear_preloading(self, component_id: str) -> None:
        raise NotImplementedError

    async def dispose(self) -> None:
        raise NotImplementedError

    def _get_eviction_candidates(self, component: ModelComponent, device: str) -> List[str]:
        raise NotImplementedError

    def _get_device_memory(self, device: str) -> DeviceMemoryInfo:
        raise NotImplementedError

    def _normalize_device(self, device: str) -> str:
        raise NotImplementedError
