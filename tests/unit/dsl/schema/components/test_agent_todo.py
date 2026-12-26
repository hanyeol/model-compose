"""Unit tests for ``AgentTodoComponentConfig`` and the action union discriminator."""

import pytest
from pydantic import TypeAdapter, ValidationError

from mindor.dsl.schema.action import (
    AgentTodoActionConfig,
    AgentTodoActionMethod,
    AgentTodoItem,
    AgentTodoItemStatus,
    AgentTodoWriteActionConfig,
)
from mindor.dsl.schema.component.impl.agent_todo.agent_todo import (
    AgentTodoComponentConfig,
    AgentTodoStorageConfig,
)


class TestAgentTodoItem:
    """`AgentTodoItem` model-level validation."""

    def test_defaults_status_to_pending(self):
        item = AgentTodoItem(content="x")
        assert item.status == AgentTodoItemStatus.PENDING
        assert item.id is None

    def test_rejects_missing_content(self):
        with pytest.raises(ValidationError):
            AgentTodoItem()

    def test_accepts_string_status(self):
        item = AgentTodoItem(content="x", status="in_progress")
        assert item.status == AgentTodoItemStatus.IN_PROGRESS

    def test_rejects_invalid_status(self):
        with pytest.raises(ValidationError):
            AgentTodoItem(content="x", status="done")


class TestAgentTodoActionDiscriminator:
    """`method` serves as the discriminator across the action union."""

    adapter = TypeAdapter(AgentTodoActionConfig)

    def test_write_resolves_to_write_config(self):
        action = self.adapter.validate_python({"method": "write", "todos": []})
        assert isinstance(action, AgentTodoWriteActionConfig)
        assert action.method == AgentTodoActionMethod.WRITE

    def test_list_defaults_status_filter_to_none(self):
        action = self.adapter.validate_python({"method": "list"})
        assert action.method == AgentTodoActionMethod.LIST
        assert action.status is None

    def test_unknown_method_rejected(self):
        with pytest.raises(ValidationError):
            self.adapter.validate_python({"method": "upsert"})


class TestMaxItemCount:
    """`max_item_count` is optional but must be ≥ 1 when provided."""

    def test_optional_by_default(self):
        cfg = AgentTodoComponentConfig(type="agent-todo")
        assert cfg.max_item_count is None

    def test_accepts_positive_value(self):
        cfg = AgentTodoComponentConfig(type="agent-todo", max_item_count=10)
        assert cfg.max_item_count == 10

    def test_rejects_zero(self):
        with pytest.raises(ValidationError):
            AgentTodoComponentConfig(type="agent-todo", max_item_count=0)

    def test_rejects_negative(self):
        with pytest.raises(ValidationError):
            AgentTodoComponentConfig(type="agent-todo", max_item_count=-1)


class TestStorageDiscriminator:
    """`storage.driver` is the discriminator over the storage union."""

    adapter = TypeAdapter(AgentTodoStorageConfig)

    def test_memory_resolves_without_fields(self):
        storage = self.adapter.validate_python({"driver": "memory"})
        assert storage.driver.value == "memory"

    def test_sqlite_defaults_path(self):
        storage = self.adapter.validate_python({"driver": "sqlite"})
        assert storage.driver.value == "sqlite"
        assert storage.path == ".agent-todo.db"

    def test_redis_requires_driver(self):
        storage = self.adapter.validate_python({"driver": "redis"})
        assert storage.driver.value == "redis"
        assert storage.host == "localhost"
        assert storage.port == 6379

    def test_unknown_driver_rejected(self):
        with pytest.raises(ValidationError):
            self.adapter.validate_python({"driver": "nosuch"})
