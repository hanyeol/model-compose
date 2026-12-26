from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Optional, Dict, List, Any
from mindor.dsl.schema.component import SqliteKeyValueStoreComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import KeyValueStoreActionConfig, SqliteKeyValueStoreActionConfig
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.utils.sql import is_valid_identifier
from ..base import KeyValueStoreDriver, KeyValueStoreDriverType, register_kv_store_service
from ..base import ComponentActionContext
from .common import KeyValueStoreAction
import asyncio, json, os, time

if TYPE_CHECKING:
    from aiosqlite import Connection as AsyncConnection

_PURGE_INTERVAL_SECONDS = 60.0
_BUSY_TIMEOUT_MS = 5000

class SqliteKeyValueStoreAction(KeyValueStoreAction):
    config: SqliteKeyValueStoreActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: SqliteKeyValueStoreActionConfig,
        connection: AsyncConnection,
        table: str,
        purge_state: Dict[str, float]
    ):
        super().__init__(owner, config)

        self.connection: AsyncConnection = connection
        self.table: str = table
        self.purge_state: Dict[str, float] = purge_state

    async def _get(
        self,
        keys: List[str],
        *,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> List[Dict[str, Any]]:
        values = await self._select_active_values(keys)
        value_map = { key: value for key, value in values }

        return [ { "key": key, "value": value_map.get(key) } for key in keys ]

    async def _set(
        self,
        keys: List[str],
        values: List[Any],
        *,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> List[Dict[str, Any]]:
        now = time.time()
        expires_at = (now + params["ttl"]) if params["ttl"] is not None else None
        rows = [ (key, self._encode_value(value), expires_at) for key, value in zip(keys, values) ]

        await self.connection.executemany(
            f"INSERT INTO {self.table} (key, value, expires_at) VALUES (?, ?, ?) "
            f"ON CONFLICT(key) DO UPDATE SET value=excluded.value, expires_at=excluded.expires_at",
            rows,
        )
        await self._purge_expired_values(now)
        await self.connection.commit()

        return [ { "key": key, "success": True } for key in keys ]

    async def _delete(
        self,
        keys: List[str],
        *,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> List[Dict[str, Any]]:
        # Compute per-key deletion status before the DELETE runs; an expired
        # row physically exists but should report as not-deleted.
        active_keys = await self._select_active_keys(keys)

        await self.connection.executemany(
            f"DELETE FROM {self.table} WHERE key = ?",
            [ (key,) for key in keys ],
        )
        await self.connection.commit()

        return [ { "key": key, "deleted": key in active_keys } for key in keys ]

    async def _exists(
        self,
        keys: List[str],
        *,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> List[Dict[str, Any]]:
        active_keys = await self._select_active_keys(keys)

        return [ { "key": key, "exists": key in active_keys } for key in keys ]

    async def _increment(
        self,
        keys: List[str],
        *,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> List[Dict[str, Any]]:
        now = time.time()
        results: List[Dict[str, Any]] = []

        # BEGIN IMMEDIATE acquires a RESERVED lock up-front so concurrent writers
        # serialize at the SQLite layer (busy_timeout handles the wait). Required
        # because the SELECT→UPSERT pair straddles an await point.
        await self.connection.execute("BEGIN IMMEDIATE")

        try:
            for key in keys:
                async with self.connection.execute(
                    f"SELECT value, expires_at FROM {self.table} "
                    f"WHERE key = ? AND (expires_at IS NULL OR expires_at > ?)",
                    (key, now),
                ) as cursor:
                    row = await cursor.fetchone()

                if row is None:
                    value = params["by"]
                    expires_at = (now + params["ttl"]) if params["ttl"] is not None else None
                else:
                    try:
                        value = int(row[0]) + params["by"]
                    except (TypeError, ValueError):
                        raise TypeError(f"increment target {key!r} is not an integer: {row[0]!r}")
                    expires_at = row[1]

                await self.connection.execute(
                    f"INSERT INTO {self.table} (key, value, expires_at) VALUES (?, ?, ?) "
                    f"ON CONFLICT(key) DO UPDATE SET value=excluded.value, expires_at=excluded.expires_at",
                    (key, str(value), expires_at),
                )

                results.append({ "key": key, "value": value })
        except BaseException:
            await self.connection.rollback()
            raise

        await self.connection.commit()

        return results

    async def _decrement(
        self,
        keys: List[str],
        *,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> List[Dict[str, Any]]:
        now = time.time()
        results: List[Dict[str, Any]] = []

        # BEGIN IMMEDIATE acquires a RESERVED lock up-front so concurrent writers
        # serialize at the SQLite layer (busy_timeout handles the wait). Required
        # because the SELECT→UPSERT pair straddles an await point.
        await self.connection.execute("BEGIN IMMEDIATE")

        try:
            for key in keys:
                async with self.connection.execute(
                    f"SELECT value, expires_at FROM {self.table} "
                    f"WHERE key = ? AND (expires_at IS NULL OR expires_at > ?)",
                    (key, now),
                ) as cursor:
                    row = await cursor.fetchone()

                if row is None:
                    value = -params["by"]
                    expires_at = (now + params["ttl"]) if params["ttl"] is not None else None
                else:
                    try:
                        value = int(row[0]) - params["by"]
                    except (TypeError, ValueError):
                        raise TypeError(f"decrement target {key!r} is not an integer: {row[0]!r}")
                    expires_at = row[1]

                await self.connection.execute(
                    f"INSERT INTO {self.table} (key, value, expires_at) VALUES (?, ?, ?) "
                    f"ON CONFLICT(key) DO UPDATE SET value=excluded.value, expires_at=excluded.expires_at",
                    (key, str(value), expires_at),
                )

                results.append({ "key": key, "value": value })
        except BaseException:
            await self.connection.rollback()
            raise

        await self.connection.commit()

        return results

    async def _select_active_keys(self, keys: List[str]) -> set:
        if not keys:
            return set()

        placeholders = ",".join("?" * len(keys))
        now = time.time()

        async with self.connection.execute(
            f"SELECT key FROM {self.table} "
            f"WHERE key IN ({placeholders}) AND (expires_at IS NULL OR expires_at > ?)",
            (*keys, now),
        ) as cursor:
            rows = await cursor.fetchall()

        return { key for (key,) in rows }

    async def _select_active_values(self, keys: List[str]) -> List[tuple]:
        if not keys:
            return []

        placeholders = ",".join("?" * len(keys))
        now = time.time()

        async with self.connection.execute(
            f"SELECT key, value FROM {self.table} "
            f"WHERE key IN ({placeholders}) AND (expires_at IS NULL OR expires_at > ?)",
            (*keys, now),
        ) as cursor:
            rows = await cursor.fetchall()

        return [ (key, self._decode_value(value)) for key, value in rows ]

    async def _purge_expired_values(self, now: float) -> None:
        # Debounced global cleanup on the write path. Riding an existing
        # write transaction keeps read paths free of side-effects, and the
        # expires_at index makes the scan cheap.
        last_purge_at = self.purge_state.get("last_purge_at", 0.0)

        if now - last_purge_at < _PURGE_INTERVAL_SECONDS:
            return

        await self.connection.execute(
            f"DELETE FROM {self.table} WHERE expires_at IS NOT NULL AND expires_at <= ?",
            (now,),
        )
        self.purge_state["last_purge_at"] = now

    def _encode_value(self, value: Any) -> str:
        if isinstance(value, (dict, list)):
            return json.dumps(value, ensure_ascii=False)

        if not isinstance(value, str):
            return str(value)

        return value

    def _decode_value(self, value: Any) -> Any:
        if value is None:
            return None

        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return value

@register_kv_store_service(KeyValueStoreDriverType.SQLITE)
class SqliteKeyValueStoreDriver(KeyValueStoreDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        if not is_valid_identifier(self.config.table):
            raise ValueError(f"Invalid sqlite table name: {self.config.table!r}. Must match [A-Za-z_][A-Za-z0-9_]*.")

        self._pool: Optional[asyncio.Queue] = None
        self._purge_state: Dict[str, float] = {}

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [ "aiosqlite" ]

    async def _start(self) -> None:
        import aiosqlite

        if self.config.path != ":memory:":
            parent = os.path.dirname(self.config.path)

            if parent:
                os.makedirs(parent, exist_ok=True)

        # `:memory:` opens a private DB per connection, so pooling makes no sense
        # there — fall back to a single-connection pool.
        pool_size = 1 if self.config.path == ":memory:" else self.config.pool_size
        self._pool = asyncio.Queue(maxsize=pool_size)

        for index in range(pool_size):
            connection = await aiosqlite.connect(self.config.path)

            # WAL enables concurrent readers alongside a single writer and keeps
            # writes off the main DB file until checkpoint. NORMAL sync trades a
            # tiny durability window for much lower write latency — appropriate
            # for a cache-shaped workload. busy_timeout lets concurrent writers
            # (each on their own connection) retry BEGIN IMMEDIATE until the
            # holder commits, instead of failing with SQLITE_BUSY.
            await connection.execute("PRAGMA journal_mode=WAL")
            await connection.execute("PRAGMA synchronous=NORMAL")
            await connection.execute(f"PRAGMA busy_timeout={_BUSY_TIMEOUT_MS}")

            if index == 0:
                await connection.execute(
                    f"CREATE TABLE IF NOT EXISTS {self.config.table} ("
                    f"  key TEXT PRIMARY KEY,"
                    f"  value TEXT,"
                    f"  expires_at REAL"
                    f")"
                )
                await connection.execute(
                    f"CREATE INDEX IF NOT EXISTS {self.config.table}_expires_at_idx "
                    f"ON {self.config.table} (expires_at) WHERE expires_at IS NOT NULL"
                )
                await connection.commit()

            self._pool.put_nowait(connection)

        await super()._start()

    async def _stop(self) -> None:
        await super()._stop()

        if self._pool is not None:
            while not self._pool.empty():
                connection = self._pool.get_nowait()
                await connection.close()

            self._pool = None

    async def _run(self, action: KeyValueStoreActionConfig, context: ComponentActionContext) -> Any:
        connection = await self._pool.get()

        try:
            return await SqliteKeyValueStoreAction(
                self.owner,
                action,
                connection,
                self.config.table,
                self._purge_state
            ).run(context)
        finally:
            self._pool.put_nowait(connection)
