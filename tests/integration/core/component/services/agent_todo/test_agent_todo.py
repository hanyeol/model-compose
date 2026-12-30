"""Tests for agent-todo component schema, storage drivers, and action lifecycle."""

import os
import tempfile

import pytest
from pydantic import TypeAdapter, ValidationError

from unittest.mock import AsyncMock, MagicMock

from mindor.dsl.schema.component import (
    ComponentConfig,
    AgentTodoComponentConfig,
    AgentTodoStorageDriverType,
    MemoryAgentTodoStorageConfig,
    SqliteAgentTodoStorageConfig,
)
from mindor.dsl.schema.action import (
    AgentTodoActionConfig,
    AgentTodoActionMethod,
    AgentTodoItemStatus,
    AgentTodoWriteActionConfig,
    AgentTodoListActionConfig,
    AgentTodoClearActionConfig,
    AgentTodoDeleteActionConfig,
)
from mindor.core.component.services.agent_todo.agent_todo import (
    AgentTodoAction,
    AgentTodoComponent,
)
from mindor.core.component.services.agent_todo.storage.drivers.memory import MemoryAgentTodoStorage
from mindor.core.component.services.agent_todo.storage.drivers.sqlite import SqliteAgentTodoStorage
from mindor.core.component.context import ComponentActionContext

from tests.async_helpers import make_mock_action_owner


@pytest.fixture
def anyio_backend():
    """Configure anyio to use asyncio backend."""
    return "asyncio"


# ──────────────────────────────────────────────
# Schema Tests
# ──────────────────────────────────────────────


class TestAgentTodoSchema:
    """Test agent-todo component and action schema validation."""

    component_adapter = TypeAdapter(ComponentConfig)

    def test_minimal_config_defaults_to_memory_storage(self):
        """A minimal config defaults storage driver to memory."""
        config = self.component_adapter.validate_python({
            "id": "todo",
            "type": "agent-todo",
            "actions": [],
        })
        assert config.type.value == "agent-todo"
        assert config.storage.driver == AgentTodoStorageDriverType.MEMORY
        assert config.max_item_count is None

    def test_sqlite_storage_config(self):
        """Explicit SQLite storage config is accepted with a custom path."""
        config = self.component_adapter.validate_python({
            "id": "todo",
            "type": "agent-todo",
            "storage": {"driver": "sqlite", "path": "./test.db"},
            "actions": [],
        })
        assert config.storage.driver == AgentTodoStorageDriverType.SQLITE
        assert config.storage.path == "./test.db"

    def test_memory_storage_config_explicit(self):
        """Explicit memory storage config is accepted."""
        config = self.component_adapter.validate_python({
            "id": "todo",
            "type": "agent-todo",
            "storage": {"driver": "memory"},
            "actions": [],
        })
        assert config.storage.driver == AgentTodoStorageDriverType.MEMORY

    def test_redis_storage_config(self):
        """Redis storage config is accepted (even though core driver is unregistered)."""
        config = self.component_adapter.validate_python({
            "id": "todo",
            "type": "agent-todo",
            "storage": {"driver": "redis", "host": "redis.local", "port": 6380},
            "actions": [],
        })
        assert config.storage.driver == AgentTodoStorageDriverType.REDIS
        assert config.storage.host == "redis.local"
        assert config.storage.port == 6380

    def test_max_item_count(self):
        """max_item_count is accepted and preserved."""
        config = self.component_adapter.validate_python({
            "id": "todo",
            "type": "agent-todo",
            "max_item_count": 25,
            "actions": [],
        })
        assert config.max_item_count == 25

    def test_action_write(self):
        """A write action config with todos is parsed correctly."""
        config = self.component_adapter.validate_python({
            "id": "todo",
            "type": "agent-todo",
            "actions": [
                {"id": "write", "method": "write", "session_id": "s1", "todos": []},
            ],
        })
        action = config.actions[0]
        assert action.method == AgentTodoActionMethod.WRITE

    def test_action_write_accepts_template_string(self):
        """A write action accepts an unresolved template string in `todos`."""
        config = self.component_adapter.validate_python({
            "id": "todo",
            "type": "agent-todo",
            "actions": [
                {"id": "write", "method": "write", "todos": "${input.todos}"},
            ],
        })
        assert config.actions[0].todos == "${input.todos}"

    def test_action_list_no_filter(self):
        """A list action config without a status filter is parsed correctly."""
        config = self.component_adapter.validate_python({
            "id": "todo",
            "type": "agent-todo",
            "actions": [
                {"id": "list", "method": "list"},
            ],
        })
        action = config.actions[0]
        assert action.method == AgentTodoActionMethod.LIST
        assert action.status is None

    def test_action_list_with_status_filter(self):
        """A list action config with a status filter is parsed correctly."""
        config = self.component_adapter.validate_python({
            "id": "todo",
            "type": "agent-todo",
            "actions": [
                {"id": "list", "method": "list", "status": "in_progress"},
            ],
        })
        assert config.actions[0].status == AgentTodoItemStatus.IN_PROGRESS

    def test_action_clear(self):
        """A clear action config is parsed correctly."""
        config = self.component_adapter.validate_python({
            "id": "todo",
            "type": "agent-todo",
            "actions": [
                {"id": "clear", "method": "clear"},
            ],
        })
        assert config.actions[0].method == AgentTodoActionMethod.CLEAR

    def test_action_delete(self):
        """A delete action config is parsed correctly."""
        config = self.component_adapter.validate_python({
            "id": "todo",
            "type": "agent-todo",
            "actions": [
                {"id": "delete", "method": "delete"},
            ],
        })
        assert config.actions[0].method == AgentTodoActionMethod.DELETE

    def test_multiple_actions(self):
        """Multiple actions of different methods can coexist."""
        config = self.component_adapter.validate_python({
            "id": "todo",
            "type": "agent-todo",
            "actions": [
                {"id": "write", "method": "write", "todos": []},
                {"id": "list",  "method": "list"},
                {"id": "clear", "method": "clear"},
            ],
        })
        assert len(config.actions) == 3
        methods = [a.method for a in config.actions]
        assert methods == [
            AgentTodoActionMethod.WRITE,
            AgentTodoActionMethod.LIST,
            AgentTodoActionMethod.CLEAR,
        ]

    def test_default_session_id(self):
        """When session_id is omitted, schema default `__session__` is used."""
        config = self.component_adapter.validate_python({
            "id": "todo",
            "type": "agent-todo",
            "actions": [
                {"id": "list", "method": "list"},
            ],
        })
        assert config.actions[0].session_id == "__session__"


# ──────────────────────────────────────────────
# Schema Negative Cases
# ──────────────────────────────────────────────


class TestAgentTodoSchemaNegative:
    """Test invalid configs produce ValidationError."""

    component_adapter = TypeAdapter(ComponentConfig)

    def test_invalid_storage_driver(self):
        """An unknown storage driver is rejected."""
        with pytest.raises(ValidationError):
            self.component_adapter.validate_python({
                "id": "todo",
                "type": "agent-todo",
                "storage": {"driver": "nosuch"},
                "actions": [],
            })

    def test_invalid_method(self):
        """An unknown action method is rejected."""
        with pytest.raises(ValidationError):
            self.component_adapter.validate_python({
                "id": "todo",
                "type": "agent-todo",
                "actions": [
                    {"id": "bad", "method": "invalid"},
                ],
            })

    def test_write_requires_todos(self):
        """Write action requires the `todos` field."""
        with pytest.raises(ValidationError):
            self.component_adapter.validate_python({
                "id": "todo",
                "type": "agent-todo",
                "actions": [
                    {"id": "w", "method": "write", "session_id": "s1"},
                ],
            })

    def test_list_rejects_invalid_status_filter(self):
        """List action rejects an invalid status enum value in `status`."""
        with pytest.raises(ValidationError):
            self.component_adapter.validate_python({
                "id": "todo",
                "type": "agent-todo",
                "actions": [
                    {"id": "l", "method": "list", "status": "done"},
                ],
            })

    def test_max_item_count_zero_rejected(self):
        """max_item_count below 1 is rejected (Field constraint ge=1)."""
        with pytest.raises(ValidationError):
            self.component_adapter.validate_python({
                "id": "todo",
                "type": "agent-todo",
                "max_item_count": 0,
                "actions": [],
            })

    def test_max_item_count_negative_rejected(self):
        """A negative max_item_count is rejected."""
        with pytest.raises(ValidationError):
            self.component_adapter.validate_python({
                "id": "todo",
                "type": "agent-todo",
                "max_item_count": -5,
                "actions": [],
            })


# ──────────────────────────────────────────────
# Memory Storage Driver Tests
# ──────────────────────────────────────────────


def make_memory_storage() -> MemoryAgentTodoStorage:
    return MemoryAgentTodoStorage(MemoryAgentTodoStorageConfig())


class TestMemoryAgentTodoStorage:
    """Test in-memory storage driver operations."""

    @pytest.mark.anyio
    async def test_load_empty_session(self):
        """Loading an unknown session returns []."""
        storage = make_memory_storage()
        await storage.configure()
        assert await storage.load("nope") == []

    @pytest.mark.anyio
    async def test_save_and_load(self):
        """Items saved can be loaded back verbatim."""
        storage = make_memory_storage()
        await storage.configure()
        items = [
            {"id": "a", "content": "first", "status": "pending"},
            {"id": "b", "content": "second", "status": "in_progress"},
        ]
        await storage.save("s1", items)
        assert await storage.load("s1") == items

    @pytest.mark.anyio
    async def test_save_overwrites(self):
        """Saving to the same session replaces the previous list."""
        storage = make_memory_storage()
        await storage.configure()
        await storage.save("s1", [{"id": "a", "content": "v1", "status": "pending"}])
        await storage.save("s1", [{"id": "b", "content": "v2", "status": "completed"}])
        loaded = await storage.load("s1")
        assert loaded == [{"id": "b", "content": "v2", "status": "completed"}]

    @pytest.mark.anyio
    async def test_delete(self):
        """Deleting a session removes its items."""
        storage = make_memory_storage()
        await storage.configure()
        await storage.save("s1", [{"id": "a", "content": "x", "status": "pending"}])
        await storage.delete("s1")
        assert await storage.load("s1") == []

    @pytest.mark.anyio
    async def test_delete_nonexistent(self):
        """Deleting an unknown session is a no-op."""
        storage = make_memory_storage()
        await storage.configure()
        await storage.delete("nope")  # should not raise

    @pytest.mark.anyio
    async def test_multiple_sessions_isolated(self):
        """Different sessions store independent lists."""
        storage = make_memory_storage()
        await storage.configure()
        await storage.save("s1", [{"id": "a", "content": "x", "status": "pending"}])
        await storage.save("s2", [{"id": "b", "content": "y", "status": "completed"}])
        assert len(await storage.load("s1")) == 1
        assert (await storage.load("s2"))[0]["content"] == "y"

    @pytest.mark.anyio
    async def test_load_returns_copy_not_internal_reference(self):
        """Mutating a loaded list must not corrupt internal state."""
        storage = make_memory_storage()
        await storage.configure()
        await storage.save("s1", [{"id": "a", "content": "x", "status": "pending"}])

        loaded = await storage.load("s1")
        loaded.append({"id": "poisoned", "content": "z", "status": "completed"})
        loaded[0]["content"] = "mutated"

        fresh = await storage.load("s1")
        assert len(fresh) == 1
        assert fresh[0]["content"] == "x"

    @pytest.mark.anyio
    async def test_close_clears_state(self):
        """close() drops all in-memory session data."""
        storage = make_memory_storage()
        await storage.configure()
        await storage.save("s1", [{"id": "a", "content": "x", "status": "pending"}])
        await storage.close()
        assert await storage.load("s1") == []


# ──────────────────────────────────────────────
# SQLite Storage Driver Tests
# ──────────────────────────────────────────────


@pytest.fixture
async def sqlite_storage():
    """Provide a temporary SQLite storage instance for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        config = SqliteAgentTodoStorageConfig(path=os.path.join(tmpdir, "todo.db"))
        storage = SqliteAgentTodoStorage(config)
        await storage.configure()
        yield storage
        await storage.close()


class TestSqliteAgentTodoStorage:
    """Test SQLite-backed storage driver operations."""

    @pytest.mark.anyio
    async def test_load_empty_session(self, sqlite_storage):
        """Loading an unknown session returns []."""
        assert await sqlite_storage.load("new-session") == []

    @pytest.mark.anyio
    async def test_save_and_load(self, sqlite_storage):
        """Items saved round-trip through SQLite."""
        items = [
            {"id": "a", "content": "hello", "status": "pending"},
            {"id": "b", "content": "world", "status": "in_progress"},
        ]
        await sqlite_storage.save("s1", items)
        assert await sqlite_storage.load("s1") == items

    @pytest.mark.anyio
    async def test_save_overwrites(self, sqlite_storage):
        """Saving twice for the same session overwrites the previous list."""
        await sqlite_storage.save("s1", [{"id": "a", "content": "v1", "status": "pending"}])
        await sqlite_storage.save("s1", [{"id": "b", "content": "v2", "status": "completed"}])
        loaded = await sqlite_storage.load("s1")
        assert loaded == [{"id": "b", "content": "v2", "status": "completed"}]

    @pytest.mark.anyio
    async def test_delete(self, sqlite_storage):
        """Deleting a session removes its row."""
        await sqlite_storage.save("s1", [{"id": "a", "content": "x", "status": "pending"}])
        await sqlite_storage.delete("s1")
        assert await sqlite_storage.load("s1") == []

    @pytest.mark.anyio
    async def test_delete_nonexistent(self, sqlite_storage):
        """Deleting an unknown session is a no-op."""
        await sqlite_storage.delete("nope")  # should not raise

    @pytest.mark.anyio
    async def test_multiple_sessions(self, sqlite_storage):
        """Different sessions are stored independently."""
        await sqlite_storage.save("s1", [{"id": "a", "content": "x", "status": "pending"}])
        await sqlite_storage.save("s2", [{"id": "b", "content": "y", "status": "completed"}])
        assert len(await sqlite_storage.load("s1")) == 1
        assert (await sqlite_storage.load("s2"))[0]["content"] == "y"

    @pytest.mark.anyio
    async def test_unicode_content_preserved(self, sqlite_storage):
        """Non-ASCII content round-trips without mojibake."""
        items = [{"id": "a", "content": "안녕 🌊", "status": "pending"}]
        await sqlite_storage.save("s1", items)
        assert await sqlite_storage.load("s1") == items

    @pytest.mark.anyio
    async def test_persistence_across_reopen(self):
        """Closing and reopening the same DB file preserves state."""
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "persist.db")
            items = [{"id": "a", "content": "x", "status": "pending"}]

            storage_a = SqliteAgentTodoStorage(SqliteAgentTodoStorageConfig(path=path))
            await storage_a.configure()
            await storage_a.save("s1", items)
            await storage_a.close()

            storage_b = SqliteAgentTodoStorage(SqliteAgentTodoStorageConfig(path=path))
            await storage_b.configure()
            try:
                assert await storage_b.load("s1") == items
            finally:
                await storage_b.close()

    @pytest.mark.anyio
    async def test_creates_table_named_agent_todo(self, sqlite_storage):
        """The storage driver creates a single table literally named `agent_todo`."""
        cursor = await sqlite_storage._database.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
        tables = [row[0] async for row in cursor]
        assert tables == ["agent_todo"]


# ──────────────────────────────────────────────
# Action E2E Tests (with real memory storage)
# ──────────────────────────────────────────────


@pytest.fixture
def mock_context():
    """A ComponentActionContext stand-in whose render_variable is a passthrough."""
    context = MagicMock(spec=ComponentActionContext)
    context.cancellation_token = None
    async def render_variable(value, ignore_files=False):
        return value
    context.render_variable = AsyncMock(side_effect=render_variable)
    context.register_source = MagicMock()
    return context


def make_component_config(**overrides) -> AgentTodoComponentConfig:
    """Build a minimal validated AgentTodoComponentConfig."""
    base = {
        "id": "todo",
        "type": "agent-todo",
        "actions": [],
    }
    base.update(overrides)
    return TypeAdapter(ComponentConfig).validate_python(base)


def make_action(action_config: AgentTodoActionConfig, component_config: AgentTodoComponentConfig) -> AgentTodoAction:
    return AgentTodoAction(make_mock_action_owner(), action_config, component_config.max_item_count)


class TestAgentTodoActionWrite:
    """Test the `write` method's normalization and validation."""

    @pytest.mark.anyio
    async def test_write_persists_items(self, mock_context):
        """A write action persists the provided items under the given session."""
        storage = make_memory_storage()
        await storage.configure()
        component_config = make_component_config()

        action_config = AgentTodoWriteActionConfig(
            method="write", session_id="s1",
            todos=[{"content": "first"}, {"content": "second", "status": "in_progress"}],
        )
        await make_action(action_config, component_config).run(mock_context, storage)

        stored = await storage.load("s1")
        assert len(stored) == 2
        assert stored[0]["content"] == "first"
        assert stored[1]["content"] == "second"

    @pytest.mark.anyio
    async def test_write_assigns_ids_when_missing(self, mock_context):
        """Items without `id` get a server-assigned non-empty id."""
        storage = make_memory_storage()
        await storage.configure()
        component_config = make_component_config()

        action_config = AgentTodoWriteActionConfig(
            method="write", session_id="s1",
            todos=[{"content": "a"}, {"content": "b"}],
        )
        await make_action(action_config, component_config).run(mock_context, storage)

        stored = await storage.load("s1")
        assert all(isinstance(item["id"], str) and item["id"] for item in stored)
        assert stored[0]["id"] != stored[1]["id"]

    @pytest.mark.anyio
    async def test_write_preserves_explicit_ids(self, mock_context):
        """Items with an explicit `id` keep that id after persistence."""
        storage = make_memory_storage()
        await storage.configure()
        component_config = make_component_config()

        action_config = AgentTodoWriteActionConfig(
            method="write", session_id="s1",
            todos=[{"id": "custom-id", "content": "a"}],
        )
        await make_action(action_config, component_config).run(mock_context, storage)

        stored = await storage.load("s1")
        assert stored[0]["id"] == "custom-id"

    @pytest.mark.anyio
    async def test_write_defaults_status_to_pending(self, mock_context):
        """Items without `status` default to `pending`."""
        storage = make_memory_storage()
        await storage.configure()
        component_config = make_component_config()

        action_config = AgentTodoWriteActionConfig(
            method="write", session_id="s1",
            todos=[{"content": "no-status"}],
        )
        await make_action(action_config, component_config).run(mock_context, storage)

        stored = await storage.load("s1")
        assert stored[0]["status"] == "pending"

    @pytest.mark.anyio
    async def test_write_accepts_enum_status_value(self, mock_context):
        """`status` as the AgentTodoItemStatus enum is normalized to its string value."""
        storage = make_memory_storage()
        await storage.configure()
        component_config = make_component_config()

        action_config = AgentTodoWriteActionConfig(
            method="write", session_id="s1",
            todos=[{"content": "x", "status": AgentTodoItemStatus.COMPLETED}],
        )
        await make_action(action_config, component_config).run(mock_context, storage)

        assert (await storage.load("s1"))[0]["status"] == "completed"

    @pytest.mark.anyio
    async def test_second_write_replaces_first_entirely(self, mock_context):
        """Two writes against the same session: the second fully replaces the first list."""
        storage = make_memory_storage()
        await storage.configure()
        component_config = make_component_config()

        first = AgentTodoWriteActionConfig(
            method="write", session_id="s1",
            todos=[{"content": "a"}, {"content": "b"}, {"content": "c"}],
        )
        await make_action(first, component_config).run(mock_context, storage)

        second = AgentTodoWriteActionConfig(
            method="write", session_id="s1",
            todos=[{"content": "only-one"}],
        )
        await make_action(second, component_config).run(mock_context, storage)

        stored = await storage.load("s1")
        assert [item["content"] for item in stored] == ["only-one"]

    @pytest.mark.anyio
    async def test_write_empty_list_clears_session(self, mock_context):
        """Writing an empty list is a legal way to empty a session."""
        storage = make_memory_storage()
        await storage.configure()
        component_config = make_component_config()
        await storage.save("s1", [{"id": "a", "content": "x", "status": "pending"}])

        empty = AgentTodoWriteActionConfig(method="write", session_id="s1", todos=[])
        await make_action(empty, component_config).run(mock_context, storage)

        assert await storage.load("s1") == []

    @pytest.mark.anyio
    async def test_write_rejects_non_list_after_render(self, mock_context):
        """A non-list `todos` after rendering raises TypeError."""
        storage = make_memory_storage()
        await storage.configure()
        component_config = make_component_config()

        action_config = AgentTodoWriteActionConfig(method="write", session_id="s1", todos="not-a-list")
        with pytest.raises(TypeError, match=r"'todos' must be a list"):
            await make_action(action_config, component_config).run(mock_context, storage)

    @pytest.mark.anyio
    async def test_write_rejects_non_dict_item(self, mock_context):
        """A non-dict todos[i] raises TypeError."""
        storage = make_memory_storage()
        await storage.configure()
        component_config = make_component_config()

        action_config = AgentTodoWriteActionConfig(
            method="write", session_id="s1",
            todos=[{"content": "ok"}, "not-a-dict"],
        )
        with pytest.raises(TypeError, match=r"todos\[1\] must be a dict"):
            await make_action(action_config, component_config).run(mock_context, storage)

    @pytest.mark.anyio
    async def test_write_rejects_empty_content(self, mock_context):
        """An empty content string is rejected."""
        storage = make_memory_storage()
        await storage.configure()
        component_config = make_component_config()

        action_config = AgentTodoWriteActionConfig(
            method="write", session_id="s1",
            todos=[{"content": ""}],
        )
        with pytest.raises(ValueError, match=r"content must be a non-empty string"):
            await make_action(action_config, component_config).run(mock_context, storage)

    @pytest.mark.anyio
    async def test_write_rejects_non_string_content(self, mock_context):
        """A non-string content is rejected."""
        storage = make_memory_storage()
        await storage.configure()
        component_config = make_component_config()

        action_config = AgentTodoWriteActionConfig(
            method="write", session_id="s1",
            todos=[{"content": 123}],
        )
        with pytest.raises(ValueError, match=r"content must be a non-empty string"):
            await make_action(action_config, component_config).run(mock_context, storage)

    @pytest.mark.anyio
    async def test_write_rejects_invalid_status(self, mock_context):
        """An out-of-enum status value is rejected at the action layer."""
        storage = make_memory_storage()
        await storage.configure()
        component_config = make_component_config()

        action_config = AgentTodoWriteActionConfig(
            method="write", session_id="s1",
            todos=[{"content": "x", "status": "done"}],
        )
        with pytest.raises(ValueError, match=r"status must be one of"):
            await make_action(action_config, component_config).run(mock_context, storage)

    @pytest.mark.anyio
    async def test_write_rejects_over_max_item_count(self, mock_context):
        """Exceeding max_item_count raises ValueError, no items are persisted."""
        storage = make_memory_storage()
        await storage.configure()
        component_config = make_component_config(max_item_count=2)

        action_config = AgentTodoWriteActionConfig(
            method="write", session_id="s1",
            todos=[{"content": f"t{i}"} for i in range(3)],
        )
        with pytest.raises(ValueError, match=r"exceeds max_item_count=2"):
            await make_action(action_config, component_config).run(mock_context, storage)

        assert await storage.load("s1") == []

    @pytest.mark.anyio
    async def test_write_equals_max_item_count_allowed(self, mock_context):
        """An exactly-at-the-cap write is allowed."""
        storage = make_memory_storage()
        await storage.configure()
        component_config = make_component_config(max_item_count=3)

        action_config = AgentTodoWriteActionConfig(
            method="write", session_id="s1",
            todos=[{"content": f"t{i}"} for i in range(3)],
        )
        await make_action(action_config, component_config).run(mock_context, storage)
        assert len(await storage.load("s1")) == 3


class TestAgentTodoActionList:
    """Test the `list` method and its status filter."""

    @pytest.mark.anyio
    async def test_list_returns_empty_for_new_session(self, mock_context):
        """Listing an unknown session returns []."""
        storage = make_memory_storage()
        await storage.configure()
        component_config = make_component_config()

        action_config = AgentTodoListActionConfig(method="list", session_id="nope")
        result = await make_action(action_config, component_config).run(mock_context, storage)
        assert result == []

    @pytest.mark.anyio
    async def test_list_returns_all_items(self, mock_context):
        """Listing without a filter returns every stored item."""
        storage = make_memory_storage()
        await storage.configure()
        component_config = make_component_config()

        await storage.save("s1", [
            {"id": "a", "content": "x", "status": "pending"},
            {"id": "b", "content": "y", "status": "completed"},
        ])

        action_config = AgentTodoListActionConfig(method="list", session_id="s1")
        result = await make_action(action_config, component_config).run(mock_context, storage)
        assert len(result) == 2

    @pytest.mark.anyio
    async def test_list_filters_by_status(self, mock_context):
        """Listing with a status filter returns only matching items."""
        storage = make_memory_storage()
        await storage.configure()
        component_config = make_component_config()

        await storage.save("s1", [
            {"id": "a", "content": "x", "status": "pending"},
            {"id": "b", "content": "y", "status": "in_progress"},
            {"id": "c", "content": "z", "status": "pending"},
        ])

        action_config = AgentTodoListActionConfig(
            method="list", session_id="s1",
            status=AgentTodoItemStatus.PENDING,
        )
        result = await make_action(action_config, component_config).run(mock_context, storage)
        assert [item["id"] for item in result] == ["a", "c"]

    @pytest.mark.anyio
    async def test_list_registers_result_as_source(self, mock_context):
        """`list` calls register_source('result', items) on the context."""
        storage = make_memory_storage()
        await storage.configure()
        component_config = make_component_config()
        await storage.save("s1", [{"id": "a", "content": "x", "status": "pending"}])

        action_config = AgentTodoListActionConfig(method="list", session_id="s1")
        await make_action(action_config, component_config).run(mock_context, storage)

        mock_context.register_source.assert_called_with("result", [
            {"id": "a", "content": "x", "status": "pending"},
        ])


class TestAgentTodoActionClearAndDelete:
    """Test the `clear` and `delete` methods."""

    @pytest.mark.anyio
    async def test_clear_empties_session(self, mock_context):
        """`clear` leaves an empty-list state for the session."""
        storage = make_memory_storage()
        await storage.configure()
        component_config = make_component_config()

        await storage.save("s1", [{"id": "a", "content": "x", "status": "pending"}])

        action_config = AgentTodoClearActionConfig(method="clear", session_id="s1")
        await make_action(action_config, component_config).run(mock_context, storage)

        assert await storage.load("s1") == []

    @pytest.mark.anyio
    async def test_clear_leaves_other_sessions_intact(self, mock_context):
        """`clear` affects only the targeted session."""
        storage = make_memory_storage()
        await storage.configure()
        component_config = make_component_config()

        await storage.save("s1", [{"id": "a", "content": "x", "status": "pending"}])
        await storage.save("s2", [{"id": "b", "content": "y", "status": "completed"}])

        action_config = AgentTodoClearActionConfig(method="clear", session_id="s1")
        await make_action(action_config, component_config).run(mock_context, storage)

        assert await storage.load("s1") == []
        assert len(await storage.load("s2")) == 1

    @pytest.mark.anyio
    async def test_delete_removes_session(self, mock_context):
        """`delete` removes the session entry."""
        storage = make_memory_storage()
        await storage.configure()
        component_config = make_component_config()

        await storage.save("s1", [{"id": "a", "content": "x", "status": "pending"}])

        action_config = AgentTodoDeleteActionConfig(method="delete", session_id="s1")
        await make_action(action_config, component_config).run(mock_context, storage)

        assert await storage.load("s1") == []

    @pytest.mark.anyio
    async def test_delete_nonexistent_session_is_noop(self, mock_context):
        """`delete` on an unknown session does not raise."""
        storage = make_memory_storage()
        await storage.configure()
        component_config = make_component_config()

        action_config = AgentTodoDeleteActionConfig(method="delete", session_id="never-saved")
        await make_action(action_config, component_config).run(mock_context, storage)


# ──────────────────────────────────────────────
# session_id Validation Tests
# ──────────────────────────────────────────────


class TestSessionIdValidation:
    """An empty session_id must be rejected for every action method."""

    @pytest.mark.anyio
    @pytest.mark.parametrize("action_config", [
        AgentTodoWriteActionConfig(method="write", session_id="", todos=[]),
        AgentTodoListActionConfig(method="list", session_id=""),
        AgentTodoClearActionConfig(method="clear", session_id=""),
        AgentTodoDeleteActionConfig(method="delete", session_id=""),
    ])
    async def test_empty_session_id_raises(self, mock_context, action_config):
        """An empty session_id raises ValueError regardless of method."""
        storage = make_memory_storage()
        await storage.configure()
        component_config = make_component_config()

        with pytest.raises(ValueError, match="'session_id' is required"):
            await make_action(action_config, component_config).run(mock_context, storage)


# ──────────────────────────────────────────────
# Full Lifecycle (write → list → clear → list)
# ──────────────────────────────────────────────


class TestAgentTodoActionFullLifecycle:
    """Exercise a realistic agent-use scenario across methods."""

    @pytest.mark.anyio
    async def test_write_list_update_clear_cycle(self, mock_context):
        """A write-then-overwrite-then-clear sequence yields the expected intermediate states."""
        storage = make_memory_storage()
        await storage.configure()
        component_config = make_component_config()

        # Initial write
        await make_action(
            AgentTodoWriteActionConfig(
                method="write", session_id="s1",
                todos=[
                    {"content": "plan", "status": "in_progress"},
                    {"content": "code", "status": "pending"},
                ],
            ),
            component_config,
        ).run(mock_context, storage)

        pending = await make_action(
            AgentTodoListActionConfig(
                method="list", session_id="s1", status=AgentTodoItemStatus.PENDING,
            ),
            component_config,
        ).run(mock_context, storage)
        assert [item["content"] for item in pending] == ["code"]

        # Overwrite — simulate LLM re-writing the whole list after progress.
        await make_action(
            AgentTodoWriteActionConfig(
                method="write", session_id="s1",
                todos=[
                    {"content": "plan", "status": "completed"},
                    {"content": "code", "status": "in_progress"},
                    {"content": "review", "status": "pending"},
                ],
            ),
            component_config,
        ).run(mock_context, storage)

        completed = await make_action(
            AgentTodoListActionConfig(
                method="list", session_id="s1", status=AgentTodoItemStatus.COMPLETED,
            ),
            component_config,
        ).run(mock_context, storage)
        assert [item["content"] for item in completed] == ["plan"]

        # Clear
        await make_action(
            AgentTodoClearActionConfig(method="clear", session_id="s1"),
            component_config,
        ).run(mock_context, storage)

        remaining = await make_action(
            AgentTodoListActionConfig(method="list", session_id="s1"),
            component_config,
        ).run(mock_context, storage)
        assert remaining == []


# ──────────────────────────────────────────────
# AgentTodoComponent Lifecycle Tests
# ──────────────────────────────────────────────


def make_lifecycle_global_configs():
    from mindor.core.component.base import ComponentGlobalConfigs
    return ComponentGlobalConfigs(components=[], listeners=[], gateways=[], workflows=[])


class TestAgentTodoComponentLifecycle:
    """Test AgentTodoComponent service-boundary: driver creation, start/stop, run."""

    def test_component_creates_default_memory_storage(self):
        """A minimal config yields an in-process memory storage driver."""
        config = make_component_config()
        comp = AgentTodoComponent("todo", config, make_lifecycle_global_configs(), None, daemon=False)
        assert isinstance(comp._storage, MemoryAgentTodoStorage)

    def test_component_creates_sqlite_storage(self):
        """An explicit sqlite config yields a SqliteAgentTodoStorage driver."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = make_component_config(storage={"driver": "sqlite", "path": os.path.join(tmpdir, "c.db")})
            comp = AgentTodoComponent("todo", config, make_lifecycle_global_configs(), None, daemon=False)
            assert isinstance(comp._storage, SqliteAgentTodoStorage)

    @pytest.mark.anyio
    async def test_start_and_stop_initialize_and_close_sqlite(self):
        """_start configures the SQLite DB; _stop closes it cleanly."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = make_component_config(storage={"driver": "sqlite", "path": os.path.join(tmpdir, "c.db")})
            comp = AgentTodoComponent("todo", config, make_lifecycle_global_configs(), None, daemon=False)

            await comp._start()
            assert await comp._storage.load("s1") == []

            await comp._stop()

    @pytest.mark.anyio
    async def test_run_dispatches_to_action(self, mock_context):
        """_run executes a write action end-to-end through the component."""
        config = make_component_config()
        comp = AgentTodoComponent("todo", config, make_lifecycle_global_configs(), None, daemon=False)
        await comp._start()
        try:
            action_config = AgentTodoWriteActionConfig(
                method="write", session_id="s1",
                todos=[{"content": "hello"}],
            )
            await comp._run(action_config, mock_context)

            list_config = AgentTodoListActionConfig(method="list", session_id="s1")
            items = await comp._run(list_config, mock_context)
            assert len(items) == 1
            assert items[0]["content"] == "hello"
        finally:
            await comp._stop()

    def test_unsupported_storage_driver_raises(self, monkeypatch):
        """An empty storage registry should raise a clear ValueError."""
        from mindor.core.component.services.agent_todo import agent_todo as mod

        monkeypatch.setattr(mod, "AgentTodoStorageRegistry", {}, raising=True)

        config = make_component_config()
        with pytest.raises(ValueError, match="Unsupported agent todo storage driver"):
            AgentTodoComponent("todo", config, make_lifecycle_global_configs(), None, daemon=False)

    def test_get_setup_requirements_sqlite_includes_aiosqlite(self):
        """SQLite driver contributes aiosqlite to setup requirements."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = make_component_config(storage={"driver": "sqlite", "path": os.path.join(tmpdir, "c.db")})
            comp = AgentTodoComponent("todo", config, make_lifecycle_global_configs(), None, daemon=False)
            reqs = comp._get_setup_requirements()
            assert reqs is not None
            assert "aiosqlite" in reqs

    def test_get_setup_requirements_memory_is_none(self):
        """The memory driver contributes nothing to setup requirements."""
        config = make_component_config()
        comp = AgentTodoComponent("todo", config, make_lifecycle_global_configs(), None, daemon=False)
        assert comp._get_setup_requirements() is None
