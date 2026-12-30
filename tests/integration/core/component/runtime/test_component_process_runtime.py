"""Tests for component process runtime, including worker, manager, and integration scenarios."""

from multiprocessing import Queue

import pytest

from mindor.core.component.base import ComponentGlobalConfigs
from mindor.core.component.component import create_component
from mindor.core.component.runtime.process import ComponentProcessRuntimeManager
from mindor.core.component.runtime.process.local import ComponentLocalProcessRuntimeWorker
from mindor.core.foundation.runtime.ipc_message import IpcMessage, IpcMessageType
from mindor.core.foundation.runtime.ipc_queue_channel import IpcQueueChannel
from mindor.dsl.schema.action import LocalShellActionConfig
from mindor.dsl.schema.component.impl.shell import LocalShellComponentConfig
from mindor.dsl.schema.runtime import ProcessRuntimeConfig


@pytest.fixture
def anyio_backend():
    """Configure anyio to use asyncio backend."""
    return "asyncio"


@pytest.fixture
def global_configs():
    """Fixture for global configs."""
    return ComponentGlobalConfigs(
        components=[],
        listeners=[],
        gateways=[],
        workflows=[]
    )


class TestComponentLocalProcessRuntimeWorker:
    """Test ComponentLocalProcessRuntimeWorker class."""

    def test_worker_initialization(self, global_configs):
        """Test ComponentLocalProcessRuntimeWorker initialization."""
        config = LocalShellComponentConfig(
            id="test-shell",
            type="shell",
            driver="local",
            runtime=ProcessRuntimeConfig(type="process"),
            command=[ "echo", "test" ]
        )

        request_queue = Queue()
        response_queue = Queue()

        worker = ComponentLocalProcessRuntimeWorker(
            "test-shell",
            config,
            global_configs,
            IpcQueueChannel(in_queue=request_queue, out_queue=response_queue),
        )

        assert worker.worker_id == "test-shell"
        assert worker.component_config == config
        assert worker.global_configs == global_configs
        assert worker.component is None


class TestComponentProcessRuntimeManager:
    """Test ComponentProcessRuntimeManager class."""

    def test_manager_initialization_with_process_runtime(self, global_configs):
        """Test manager initialization with process runtime config."""
        config = LocalShellComponentConfig(
            id="test-shell",
            type="shell",
            driver="local",
            runtime=ProcessRuntimeConfig(
                type="process",
                start_timeout="30s",
                stop_timeout="10s"
            ),
            command=[ "echo", "Hello" ]
        )

        manager = ComponentProcessRuntimeManager(
            "test-shell",
            config,
            global_configs
        )

        assert manager.worker_id == "test-shell"
        assert manager.component_config == config
        assert manager.global_configs == global_configs
        assert manager._start_timeout == 30.0
        assert manager._stop_timeout == 10.0

    def test_manager_initialization_with_custom_config(self, global_configs):
        """Test manager with custom process runtime configuration."""
        config = LocalShellComponentConfig(
            id="custom-shell",
            type="shell",
            driver="local",
            runtime=ProcessRuntimeConfig(
                type="process",
                env={"TEST_VAR": "test_value"},
                start_timeout="2m",
                stop_timeout="30s"
            ),
            command=["echo", "Custom"]
        )

        manager = ComponentProcessRuntimeManager(
            "custom-shell",
            config,
            global_configs
        )

        assert manager._runtime_config.env["TEST_VAR"] == "test_value"
        assert manager._start_timeout == 120.0  # 2m = 120s


class TestComponentIntegration:
    """Integration tests for component with process runtime."""

    def test_create_component_with_process_runtime(self, global_configs):
        """Test creating component with process runtime."""
        config = LocalShellComponentConfig(
            id="test-component",
            type="shell",
            driver="local",
            runtime=ProcessRuntimeConfig(type="process"),
            command=[ "echo", "test" ]
        )

        component = create_component(
            "test-component",
            config,
            global_configs,
            None,
            daemon=False,
        )

        assert component is not None
        assert component.id == "test-component"
        assert isinstance(component.config.runtime, ProcessRuntimeConfig)
        assert component._runtime_manager is None

    @pytest.mark.anyio
    async def test_component_lifecycle(self, global_configs):
        """Test component lifecycle with process runtime."""
        config = LocalShellComponentConfig(
            id="process-shell",
            type="shell",
            driver="local",
            runtime=ProcessRuntimeConfig(
                type="process",
                start_timeout="10s",
                stop_timeout="5s"
            ),
            actions=[
                LocalShellActionConfig(
                    id="default",
                    command=[ "echo", "Hello from process" ],
                    default=True
                )
            ]
        )

        component = create_component(
            "process-shell",
            config,
            global_configs,
            None,
            daemon=False,
        )

        await component.setup()
        await component.start()

        # Should have process manager created
        assert component._runtime_manager is not None
        assert isinstance(component._runtime_manager, ComponentProcessRuntimeManager)
        runtime_manager = component._runtime_manager
        assert runtime_manager._runtime.subprocess is not None
        assert runtime_manager._runtime.subprocess.is_alive()

        # Execute action through process runtime
        result = await component.run(
            action_id="__default__",
            run_id="test-run-1",
            input={}
        )

        assert result is not None
        assert result["stdout"] == "Hello from process"
        assert result["exit_code"] == 0

        await component.stop()

        # Process should be stopped
        assert runtime_manager._runtime is None

        await component.teardown()

    def test_component_config_with_actions(self, global_configs):
        """Test component with custom actions."""
        config = LocalShellComponentConfig(
            id="action-shell",
            type="shell",
            driver="local",
            runtime=ProcessRuntimeConfig(type="process"),
            command=[ "echo", "default" ],
            actions=[
                LocalShellActionConfig(
                    id="custom",
                    command=[ "echo", "custom action" ]
                )
            ]
        )

        component = create_component(
            "action-shell",
            config,
            global_configs,
            None,
            daemon=False,
        )

        assert len(component.config.actions) == 1
        assert component.config.actions[0].id == "custom"

    def test_multiple_components_with_different_configs(self, global_configs):
        """Test multiple components with different process runtime configurations."""
        config1 = LocalShellComponentConfig(
            id="component-1",
            type="shell",
            driver="local",
            runtime=ProcessRuntimeConfig(
                type="process",
                env={"WORKER": "1"}
            ),
            command=["echo", "worker-1"]
        )

        config2 = LocalShellComponentConfig(
            id="component-2",
            type="shell",
            driver="local",
            runtime=ProcessRuntimeConfig(
                type="process",
                env={"WORKER": "2"}
            ),
            command=[ "echo", "worker-2" ]
        )

        component1 = create_component("component-1", config1, global_configs, None, False)
        component2 = create_component("component-2", config2, global_configs, None, False)

        assert isinstance(component1.config.runtime, ProcessRuntimeConfig)
        assert isinstance(component2.config.runtime, ProcessRuntimeConfig)

        assert component1.config.runtime.env["WORKER"] == "1"
        assert component2.config.runtime.env["WORKER"] == "2"


class TestComponentProcessRuntimeScenarios:
    """Test various component process runtime scenarios."""

    def test_process_runtime_with_environment_variables(self, global_configs):
        """Test process runtime with environment variables."""
        config = LocalShellComponentConfig(
            id="env-test",
            type="shell",
            driver="local",
            runtime=ProcessRuntimeConfig(
                type="process",
                env={
                    "CUDA_VISIBLE_DEVICES": "0",
                    "MODEL_PATH": "/models",
                    "BATCH_SIZE": "32"
                }
            ),
            command=[ "echo", "$MODEL_PATH" ]
        )

        manager = ComponentProcessRuntimeManager(
            "env-test",
            config,
            global_configs
        )

        assert manager._runtime_config.env["CUDA_VISIBLE_DEVICES"] == "0"
        assert manager._runtime_config.env["MODEL_PATH"] == "/models"
        assert manager._runtime_config.env["BATCH_SIZE"] == "32"

    def test_process_runtime_with_timeouts(self, global_configs):
        """Test process runtime with custom timeouts."""
        config = LocalShellComponentConfig(
            id="timeout-test",
            type="shell",
            driver="local",
            runtime=ProcessRuntimeConfig(
                type="process",
                start_timeout="5m",
                stop_timeout="1m"
            ),
            command=[ "sleep", "1" ]
        )

        manager = ComponentProcessRuntimeManager(
            "timeout-test",
            config,
            global_configs
        )

        assert manager._start_timeout == 300.0  # 5m = 300s
        assert manager._stop_timeout == 60.0    # 1m = 60s

    def test_process_runtime_with_resource_limits(self, global_configs):
        """Test process runtime with resource limits."""
        config = LocalShellComponentConfig(
            id="resource-test",
            type="shell",
            driver="local",
            runtime=ProcessRuntimeConfig(
                type="process",
                max_memory="2g",
                cpu_limit=2.0
            ),
            command=[ "echo", "resource test" ]
        )

        manager = ComponentProcessRuntimeManager(
            "resource-test",
            config,
            global_configs
        )

        # Resource limits live on ProcessRuntimeConfig; ProcessRuntime reads env/timeouts only.
        # These are DSL-level configs not used by foundation layer

    def test_component_manager_attributes(self, global_configs):
        """Test ComponentProcessRuntimeManager has correct attributes."""
        config = LocalShellComponentConfig(
            id="attr-test",
            type="shell",
            driver="local",
            runtime=ProcessRuntimeConfig(type="process"),
            command=[ "echo", "test" ]
        )

        manager = ComponentProcessRuntimeManager(
            "attr-test",
            config,
            global_configs
        )

        assert hasattr(manager, "worker_id")
        assert hasattr(manager, "component_config")
        assert hasattr(manager, "global_configs")
        assert hasattr(manager, "_runtime_config")
        assert hasattr(manager, "_start_timeout")
        assert hasattr(manager, "_stop_timeout")
        assert hasattr(manager, "_runtime")
        assert hasattr(manager, "_proxy")
        assert hasattr(manager, "_channel")

        assert manager._runtime is None
        assert manager._proxy is None
        assert manager._channel is None


class TestComponentProcessRuntimeValidation:
    """Test validation and error handling."""

    def test_component_id_mismatch(self, global_configs):
        """Test component creation with different IDs."""
        config = LocalShellComponentConfig(
            id="original-id",
            type="shell",
            driver="local",
            runtime=ProcessRuntimeConfig(type="process"),
            command=[ "echo", "test" ]
        )

        manager = ComponentProcessRuntimeManager(
            "different-id",
            config,
            global_configs
        )

        assert manager.worker_id == "different-id"
        assert manager.component_config.id == "original-id"

    def test_manager_run_method_signature(self, global_configs):
        """Test ComponentProcessRuntimeManager.run method signature."""
        config = LocalShellComponentConfig(
            id="run-test",
            type="shell",
            driver="local",
            runtime=ProcessRuntimeConfig(type="process"),
            command=[ "echo", "test" ]
        )

        manager = ComponentProcessRuntimeManager(
            "run-test",
            config,
            global_configs
        )

        assert hasattr(manager, "run")
        assert callable(manager.run)
