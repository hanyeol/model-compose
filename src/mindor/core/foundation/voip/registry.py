from __future__ import annotations

from typing import Optional, Dict
from .call import VoipCall
import asyncio

class VoipCallRegistry:
    """Live calls shared between the listener that accepts them and the components that act on them."""
    def __init__(self):
        self._calls: Dict[str, VoipCall] = {}

    def register(self, call: VoipCall) -> None:
        self._calls[call.id] = call

    def unregister(self, call_id: str) -> None:
        self._calls.pop(call_id, None)

    def get(self, call_id: str) -> VoipCall:
        call = self._calls.get(call_id)

        if call is None:
            raise LookupError(f"No live call with id {call_id!r}; it has ended or belongs to another process")

        return call

class VoipDialRegistry:
    """Outgoing calls that have been placed and whose audio connection is still to arrive."""
    def __init__(self):
        self._pending: Dict[str, asyncio.Future] = {}

    def open(self, dial_id: str) -> asyncio.Future:
        future = asyncio.get_running_loop().create_future()
        self._pending[dial_id] = future

        return future

    def close(self, dial_id: str) -> None:
        self._pending.pop(dial_id, None)

    def contains(self, dial_id: Optional[str]) -> bool:
        return dial_id in self._pending

    def resolve(self, dial_id: str, call: VoipCall) -> bool:
        """Hand the connected call to whoever placed it. False if they have given up."""
        future = self._pending.pop(dial_id, None)

        if future is None or future.done():
            return False

        future.set_result(call)

        return True
