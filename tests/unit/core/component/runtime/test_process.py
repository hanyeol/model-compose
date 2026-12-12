"""Unit tests for `component/runtime/process.py`.

Scope:
- `ProcessRuntimeConfig` (DSL schema) accepts expected fields with sane defaults.
- `ComponentProcessRuntimeManager` holds the DSL config, pre-parses the
  timeouts, and exposes its pre-start state.
- `ComponentLocalProcessRuntimeWorker` initializes correctly.

End-to-end lifecycle / round-trip behavior (RUN, RESULT, STREAM_*) lives in the
integration test suite (`tests/integration/core/component/runtime/...`,
`tests/integration/core/runtime/test_ipc_stream_roundtrip.py`).
"""

from __future__ import annotations

from multiprocessing import Queue

import pytest

from mindor.core.component.base import ComponentGlobalConfigs
from mindor.core.component.runtime.process import ComponentProcessRuntimeManager
from mindor.core.component.runtime.process.local import ComponentLocalProcessRuntimeWorker
from mindor.core.foundation.runtime.ipc_queue_channel import IpcQueueChannel
from mindor.dsl.schema.component.impl.shell import LocalShellComponentConfig
from mindor.dsl.schema.runtime import ProcessRuntimeConfig, EmbeddedRuntimeConfig


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def global_configs():
    return ComponentGlobalConfigs(components=[], listeners=[], gateways=[], workflows=[])


# ---------------------------------------------------------------------------
# DSL schema
# ---------------------------------------------------------------------------

class TestProcessRuntimeConfig:
    def test_defaults(self):
        config = ProcessRuntimeConfig(type="process")
        assert config.type == "process"
        assert config.env == {}
        assert config.working_dir is None
        assert config.start_timeout is None
        assert config.stop_timeout is None
        assert config.max_memory is None
        assert config.cpu_limit is None

    def test_env(self):
        config = ProcessRuntimeConfig(type="process", env={"FOO": "bar", "BAZ": "qux"})
        assert config.env == {"FOO": "bar", "BAZ": "qux"}

    def test_custom_timeouts(self):
        config = ProcessRuntimeConfig(type="process", start_timeout="2m", stop_timeout="10s")
        assert config.start_timeout == "2m"
        assert config.stop_timeout == "10s"

    def test_working_directory(self):
        config = ProcessRuntimeConfig(type="process", working_dir="/app/workspace")
        assert config.working_dir == "/app/workspace"

    def test_resource_limits(self):
        config = ProcessRuntimeConfig(type="process", max_memory="2g", cpu_limit=2.5)
        assert config.max_memory == "2g"
        assert config.cpu_limit == 2.5


class TestEmbeddedRuntimeConfig:
    def test_minimal_config(self):
        config = EmbeddedRuntimeConfig(type="embedded")
        assert config.type == "embedded"


# ---------------------------------------------------------------------------
# ComponentProcessRuntimeManager (pre-start state only)
# ---------------------------------------------------------------------------

class TestComponentProcessRuntimeManager:
    def _make_config(self, **runtime_overrides):
        return LocalShellComponentConfig(
            id="test-shell",
            type="shell",
            driver="local",
            runtime=ProcessRuntimeConfig(type="process", **runtime_overrides),
            command=["echo", "test"],
        )

    def test_basic_initialization(self, global_configs):
        config = self._make_config()
        manager = ComponentProcessRuntimeManager("test-shell", config, global_configs)

        assert manager.worker_id == "test-shell"
        assert manager.component_config is config
        assert manager.global_configs is global_configs
        assert manager._runtime_config is config.runtime

    def test_timeouts_parsed_from_config(self, global_configs):
        config = self._make_config(
            env={"TEST_VAR": "value"},
            start_timeout="2m",
            stop_timeout="10s",
        )
        manager = ComponentProcessRuntimeManager("test-shell", config, global_configs)

        assert manager._runtime_config.env == {"TEST_VAR": "value"}
        assert manager._start_timeout == 120.0   # 2m → 120s
        assert manager._stop_timeout == 10.0

    def test_pre_start_state(self, global_configs):
        config = self._make_config()
        manager = ComponentProcessRuntimeManager("test-shell", config, global_configs)

        # Composition: no proxy / runtime handle until start()
        assert manager._proxy is None
        assert manager._channel is None
        assert manager._runtime is None

    def test_default_timeouts(self, global_configs):
        config = self._make_config()
        manager = ComponentProcessRuntimeManager("test-shell", config, global_configs)
        assert manager._start_timeout is None
        assert manager._stop_timeout is None


# ---------------------------------------------------------------------------
# ComponentLocalProcessRuntimeWorker
# ---------------------------------------------------------------------------

class TestComponentLocalProcessRuntimeWorker:
    def test_initialization(self, global_configs):
        config = LocalShellComponentConfig(
            id="w",
            type="shell",
            driver="local",
            runtime=ProcessRuntimeConfig(type="process"),
            command=["echo", "x"],
        )
        request_queue = Queue()
        response_queue = Queue()
        channel = IpcQueueChannel(in_queue=request_queue, out_queue=response_queue)

        worker = ComponentLocalProcessRuntimeWorker(
            "w", config, global_configs, channel,
        )

        assert worker.worker_id == "w"
        assert worker.component_config is config
        assert worker.global_configs is global_configs
        assert worker.channel is channel
        assert worker.component is None
