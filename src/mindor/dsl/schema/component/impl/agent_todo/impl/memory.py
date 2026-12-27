from typing import Literal
from pydantic import Field
from .common import CommonAgentTodoStorageConfig, AgentTodoStorageDriverType

class MemoryAgentTodoStorageConfig(CommonAgentTodoStorageConfig):
    driver: Literal[AgentTodoStorageDriverType.MEMORY] = Field(default=AgentTodoStorageDriverType.MEMORY, description="In-process storage backend for agent todos.")
