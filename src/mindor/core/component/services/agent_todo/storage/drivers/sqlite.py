from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Optional, List, Dict, Any
from mindor.dsl.schema.component import SqliteAgentTodoStorageConfig, AgentTodoStorageDriverType
from ..base import AgentTodoStorage, register_agent_todo_storage
import json, os

if TYPE_CHECKING:
    import aiosqlite

@register_agent_todo_storage(AgentTodoStorageDriverType.SQLITE)
class SqliteAgentTodoStorage(AgentTodoStorage):
    config: SqliteAgentTodoStorageConfig

    def __init__(self, config: SqliteAgentTodoStorageConfig):
        super().__init__(config)

        self._database: Optional[aiosqlite.Connection] = None

    def get_setup_requirements(self) -> Optional[List[str]]:
        return [ "aiosqlite" ]

    async def configure(self) -> None:
        import aiosqlite

        self._database = await aiosqlite.connect(os.path.expanduser(self.config.path))
        await self._database.execute("""
            CREATE TABLE IF NOT EXISTS agent_todo (
                session_id TEXT PRIMARY KEY,
                items TEXT NOT NULL DEFAULT '[]'
            )
        """)
        await self._database.commit()

    async def close(self) -> None:
        if self._database:
            await self._database.close()
            self._database = None

    async def load(self, session_id: str) -> List[Dict[str, Any]]:
        cursor = await self._database.execute(
            "SELECT items FROM agent_todo WHERE session_id = ?",
            ( session_id, )
        )
        row = await cursor.fetchone()

        if row is None:
            return []

        return json.loads(row[0])

    async def save(self, session_id: str, items: List[Dict[str, Any]]) -> None:
        await self._database.execute(
            """
            INSERT INTO agent_todo (session_id, items)
            VALUES (?, ?)
            ON CONFLICT(session_id) DO UPDATE SET items = excluded.items
            """,
            ( session_id, json.dumps(items, ensure_ascii=False) )
        )
        await self._database.commit()

    async def delete(self, session_id: str) -> None:
        await self._database.execute(
            "DELETE FROM agent_todo WHERE session_id = ?",
            ( session_id, )
        )
        await self._database.commit()
