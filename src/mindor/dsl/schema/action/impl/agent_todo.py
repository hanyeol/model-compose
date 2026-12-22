from typing import Union, Literal, Optional, List, Annotated, Any
from enum import Enum
from pydantic import BaseModel, Field
from .common import CommonActionConfig

class AgentTodoItemStatus(str, Enum):
    PENDING     = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED   = "completed"

class AgentTodoItem(BaseModel):
    id: Optional[str] = Field(default=None, description="Stable identifier for the todo entry; auto-assigned if omitted.")
    content: str = Field(..., description="Human-readable text describing the todo entry.")
    status: AgentTodoItemStatus = Field(default=AgentTodoItemStatus.PENDING, description="Lifecycle status of the todo entry.")

class AgentTodoActionMethod(str, Enum):
    WRITE  = "write"
    LIST   = "list"
    CLEAR  = "clear"
    DELETE = "delete"

class CommonAgentTodoActionConfig(CommonActionConfig):
    method: AgentTodoActionMethod = Field(..., description="Todo operation this action performs.")
    session_id: str = Field(default="__session__", description="Identifier of the todo session this action targets.")

class AgentTodoWriteActionConfig(CommonAgentTodoActionConfig):
    method: Literal[AgentTodoActionMethod.WRITE]
    todos: Union[List[Any], str] = Field(..., description="Full todo list to store, replacing any existing entries.")

class AgentTodoListActionConfig(CommonAgentTodoActionConfig):
    method: Literal[AgentTodoActionMethod.LIST]
    status: Optional[AgentTodoItemStatus] = Field(default=None, description="Optional status filter applied to returned entries.")

class AgentTodoClearActionConfig(CommonAgentTodoActionConfig):
    method: Literal[AgentTodoActionMethod.CLEAR]

class AgentTodoDeleteActionConfig(CommonAgentTodoActionConfig):
    method: Literal[AgentTodoActionMethod.DELETE]

AgentTodoActionConfig = Annotated[
    Union[
        AgentTodoWriteActionConfig,
        AgentTodoListActionConfig,
        AgentTodoClearActionConfig,
        AgentTodoDeleteActionConfig,
    ],
    Field(discriminator="method")
]
