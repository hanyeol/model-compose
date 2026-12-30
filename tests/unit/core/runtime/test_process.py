"""Unit tests for `core/runtime/process.py` (lifecycle only).

Scope: `LocalProcessRuntime` spawns/stops a `multiprocessing.Process` and reads
env/timeouts directly off `ProcessRuntimeConfig`. The class knows nothing about
IPC protocols — callers wire any transport (e.g., Queues) and pass the entry
point via `target`/`args`.
"""

from __future__ import annotations

import asyncio
import json
import os
import time
from multiprocessing import Queue
from multiprocessing.process import BaseProcess

import pytest

from mindor.core.runtime.process import LocalProcessRuntime
from mindor.dsl.schema.runtime import ProcessRuntimeConfig
from mindor.dsl.schema.runtime.impl.types import RuntimeType


@pytest.fixture
def anyio_backend():
    return "asyncio"


def _config(**overrides) -> ProcessRuntimeConfig:
    return ProcessRuntimeConfig(type=RuntimeType.PROCESS, **overrides)


# ---------------------------------------------------------------------------
# Module-level child entry points (must be picklable for `spawn` start method)
# ---------------------------------------------------------------------------

def _exit_immediately() -> None:
    return


def _echo_via_queue(out_q: Queue, value: str) -> None:
    out_q.put(value)


def _sleep_forever() -> None:
    time.sleep(3600)


def _read_env_var(out_q: Queue, name: str) -> None:
    out_q.put(os.environ.get(name, "<missing>"))


def _dump_env_vars(path: str, names: tuple) -> None:
    with open(path, "w") as file:
        json.dump({ name: os.environ.get(name) for name in names }, file)


# ---------------------------------------------------------------------------
# LocalProcessRuntime lifecycle
# ---------------------------------------------------------------------------

class TestLocalProcessRuntimeLifecycle:
    @pytest.mark.anyio
    async def test_initial_state(self):
        runtime = LocalProcessRuntime(entrypoint=_exit_immediately, args=(), config=_config())
        assert runtime.subprocess is None
        assert runtime.is_alive is False

    @pytest.mark.anyio
    async def test_start_spawns_subprocess(self):
        runtime = LocalProcessRuntime(entrypoint=_exit_immediately, args=(), config=_config())
        await runtime.start()
        try:
            assert isinstance(runtime.subprocess, BaseProcess)
            # The child either is alive momentarily or has already exited cleanly.
            runtime.subprocess.join(timeout=5.0)
            assert runtime.subprocess.exitcode == 0
        finally:
            await runtime.stop()
            assert runtime.is_alive is False

    @pytest.mark.anyio
    async def test_args_are_passed_to_target(self):
        out_q: Queue = Queue()
        runtime = LocalProcessRuntime(entrypoint=_echo_via_queue, args=(out_q, "hello"), config=_config())
        await runtime.start()
        try:
            assert out_q.get(timeout=5.0) == "hello"
        finally:
            await runtime.stop()

    @pytest.mark.anyio
    async def test_stop_terminates_running_child(self):
        runtime = LocalProcessRuntime(
            entrypoint=_sleep_forever,
            args=(),
            config=_config(stop_timeout="200ms"),
        )
        await runtime.start()
        try:
            assert runtime.is_alive is True
        finally:
            await runtime.stop()
            assert runtime.is_alive is False

    @pytest.mark.anyio
    async def test_env_overrides_propagate_to_child(self):
        out_q: Queue = Queue()
        runtime = LocalProcessRuntime(
            entrypoint=_read_env_var,
            args=(out_q, "MINDOR_TEST_VAR"),
            config=_config(env={"MINDOR_TEST_VAR": "from-config"}),
        )
        try:
            await runtime.start()
            assert out_q.get(timeout=5.0) == "from-config"
        finally:
            await runtime.stop()

    @pytest.mark.anyio
    async def test_env_overrides_do_not_leak_into_the_parent(self, monkeypatch, tmp_path):
        # Anything left in the controller's environment is inherited by every
        # component started afterwards, secrets and CUDA_VISIBLE_DEVICES included.
        monkeypatch.delenv("MINDOR_TEST_NEW", raising=False)
        monkeypatch.setenv("MINDOR_TEST_EXISTING", "from-parent")
        output = tmp_path / "env.json"

        runtime = LocalProcessRuntime(
            entrypoint=_dump_env_vars,
            args=(str(output), ("MINDOR_TEST_NEW", "MINDOR_TEST_EXISTING")),
            config=_config(env={"MINDOR_TEST_NEW": "from-config", "MINDOR_TEST_EXISTING": "from-config"}),
        )
        await runtime.start()
        runtime.subprocess.join(timeout=30.0)
        await runtime.stop()

        assert json.loads(output.read_text()) == {"MINDOR_TEST_NEW": "from-config", "MINDOR_TEST_EXISTING": "from-config"}
        assert "MINDOR_TEST_NEW" not in os.environ
        assert os.environ["MINDOR_TEST_EXISTING"] == "from-parent"

    @pytest.mark.anyio
    async def test_env_is_restored_when_spawning_fails(self, monkeypatch):
        monkeypatch.delenv("MINDOR_TEST_NEW", raising=False)
        runtime = LocalProcessRuntime(
            entrypoint=lambda: None, # not picklable, so `spawn` raises
            args=(),
            config=_config(env={"MINDOR_TEST_NEW": "from-config"}),
        )

        with pytest.raises(Exception):
            await runtime.start()

        assert "MINDOR_TEST_NEW" not in os.environ

    @pytest.mark.anyio
    async def test_stop_is_safe_before_start(self):
        runtime = LocalProcessRuntime(entrypoint=_exit_immediately, args=(), config=_config())
        # Must not raise when the subprocess was never spawned.
        await runtime.stop()
