"""Decision logic for the in-pod worker's venv re-exec hop.

The worker subprocess reads the START message first, decides whether the
component wants venv isolation, and ``os.execv``s into a per-component
venv when it does. These tests cover the decision predicate — the actual
provisioning + exec is OS-side and only verified end-to-end in a real pod.
"""
from __future__ import annotations

import os

import pytest

from mindor.core.foundation.runtime.ipc_message import IpcMessage, IpcMessageType
from mindor.core.component.runtime.machine.worker import _should_launch_in_venv


def _start_message(runtime_type: str) -> IpcMessage:
    """Minimum START payload that the predicate's pydantic validator will
    accept. The full component config carries much more, but only
    ``runtime.type`` is read here."""
    runtime: dict = {"type": runtime_type}

    # virtualenv runtime has one additional constraint — a pyenv driver
    # needs an explicit python version; the default python driver works
    # without extras.
    return IpcMessage(
        type=IpcMessageType.START,
        request_id="test-req",
        payload={
            "component_id": "c1",
            "component_config": {
                "type": "shell",
                "driver": "local",
                "runtime": runtime,
                "actions": [{"id": "__action__", "command": ["echo"]}],
            },
            "global_configs": {},
        },
    )


def test_virtualenv_component_triggers_reexec(monkeypatch):
    monkeypatch.delenv("MINDOR_WORKER_IN_VENV", raising=False)

    assert _should_launch_in_venv(_start_message("virtualenv")) is True


def test_process_component_does_not_trigger_reexec(monkeypatch):
    monkeypatch.delenv("MINDOR_WORKER_IN_VENV", raising=False)

    assert _should_launch_in_venv(_start_message("process")) is False


def test_embedded_component_does_not_trigger_reexec(monkeypatch):
    monkeypatch.delenv("MINDOR_WORKER_IN_VENV", raising=False)

    assert _should_launch_in_venv(_start_message("embedded")) is False


def test_already_in_venv_short_circuits_regardless_of_runtime_type(monkeypatch):
    """Post-exec worker sets ``MINDOR_WORKER_IN_VENV=1``. Even though
    ``runtime.type`` still reads ``virtualenv``, a second re-exec would be
    a loop — the predicate must short-circuit."""
    monkeypatch.setenv("MINDOR_WORKER_IN_VENV", "1")

    assert _should_launch_in_venv(_start_message("virtualenv")) is False


def test_malformed_start_payload_declines_reexec(monkeypatch):
    """A payload that fails validation must not crash the decision — the
    worker can still try to run with the original interpreter."""
    monkeypatch.delenv("MINDOR_WORKER_IN_VENV", raising=False)

    broken = IpcMessage(
        type=IpcMessageType.START,
        request_id="test-req",
        payload={"no_such_field": True},
    )

    assert _should_launch_in_venv(broken) is False
