from typing import Type, Optional, Dict, List, Any
from abc import ABC, abstractmethod
from mindor.dsl.schema.component import AgentTodoStorageDriverType
from mindor.dsl.schema.component import CommonAgentTodoStorageConfig

class AgentTodoStorage(ABC):
    def __init__(self, config: CommonAgentTodoStorageConfig):
        self.config: CommonAgentTodoStorageConfig = config

    def get_setup_requirements(self) -> Optional[List[str]]:
        return None

    @abstractmethod
    async def configure(self) -> None:
        """Initialize storage (create tables, etc.)."""
        pass

    @abstractmethod
    async def close(self) -> None:
        """Close storage connections."""
        pass

    @abstractmethod
    async def load(self, session_id: str) -> List[Dict[str, Any]]:
        """Load the session's todo items. Returns [] if no entry exists."""
        pass

    @abstractmethod
    async def save(self, session_id: str, items: List[Dict[str, Any]]) -> None:
        """Replace the session's todo items with the provided list."""
        pass

    @abstractmethod
    async def delete(self, session_id: str) -> None:
        """Remove the session's entry entirely."""
        pass

def register_agent_todo_storage(driver: AgentTodoStorageDriverType):
    def decorator(cls: Type[AgentTodoStorage]) -> Type[AgentTodoStorage]:
        AgentTodoStorageRegistry[driver] = cls
        return cls
    return decorator

AgentTodoStorageRegistry: Dict[AgentTodoStorageDriverType, Type[AgentTodoStorage]] = {}
