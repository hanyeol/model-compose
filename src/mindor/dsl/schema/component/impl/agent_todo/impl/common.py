from enum import Enum
from pydantic import BaseModel

class AgentTodoStorageDriverType(str, Enum):
    MEMORY = "memory"
    SQLITE = "sqlite"
    REDIS  = "redis"

class CommonAgentTodoStorageConfig(BaseModel):
    driver: AgentTodoStorageDriverType
