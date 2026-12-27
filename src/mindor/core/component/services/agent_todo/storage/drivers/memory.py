from typing import Dict, List, Any
from mindor.dsl.schema.component import MemoryAgentTodoStorageConfig, AgentTodoStorageDriverType
from ..base import AgentTodoStorage, register_agent_todo_storage

@register_agent_todo_storage(AgentTodoStorageDriverType.MEMORY)
class MemoryAgentTodoStorage(AgentTodoStorage):
    config: MemoryAgentTodoStorageConfig

    def __init__(self, config: MemoryAgentTodoStorageConfig):
        super().__init__(config)

        self._sessions: Dict[str, List[Dict[str, Any]]] = {}

    async def configure(self) -> None:
        pass

    async def close(self) -> None:
        self._sessions.clear()

    async def load(self, session_id: str) -> List[Dict[str, Any]]:
        return [ dict(item) for item in self._sessions.get(session_id, []) ]

    async def save(self, session_id: str, items: List[Dict[str, Any]]) -> None:
        self._sessions[session_id] = [ dict(item) for item in items ]

    async def delete(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)
