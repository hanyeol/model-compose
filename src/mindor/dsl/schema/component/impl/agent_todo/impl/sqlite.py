from typing import Literal
from pydantic import Field
from .common import CommonAgentTodoStorageConfig, AgentTodoStorageDriverType

class SqliteAgentTodoStorageConfig(CommonAgentTodoStorageConfig):
    driver: Literal[AgentTodoStorageDriverType.SQLITE] = Field(default=AgentTodoStorageDriverType.SQLITE, description="SQLite storage backend for agent todos.")
    path: str = Field(default=".agent-todo.db", description="Filesystem path to the SQLite database file.")
