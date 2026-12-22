from typing import Union, Literal, Optional, List, Annotated
from pydantic import Field
from mindor.dsl.schema.action import AgentTodoActionConfig
from .impl import *
from ..common import CommonComponentConfig, ComponentType

AgentTodoStorageConfig = Annotated[
    Union[
        MemoryAgentTodoStorageConfig,
        SqliteAgentTodoStorageConfig,
        RedisAgentTodoStorageConfig,
    ],
    Field(discriminator="driver")
]

class AgentTodoComponentConfig(CommonComponentConfig):
    type: Literal[ComponentType.AGENT_TODO]
    storage: AgentTodoStorageConfig = Field(default_factory=MemoryAgentTodoStorageConfig, description="Backend storing per-session todo lists.")
    max_item_count: Optional[int] = Field(default=None, ge=1, description="Optional cap on the number of items a session may hold.")
    actions: List[AgentTodoActionConfig] = Field(default_factory=list, description="Actions this todo component exposes to workflows.")
