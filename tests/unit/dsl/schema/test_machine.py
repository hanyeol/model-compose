"""Unit tests for the ``machines`` schema family and ``runtime.remote``."""

import pytest
from pydantic import ValidationError

from mindor.dsl.schema.compose import ComposeConfig
from mindor.dsl.schema.machine import (
    MachineType,
    GenericMachineConfig,
    RunPodMachineConfig,
    VastaiMachineConfig,
)


def _base() -> dict:
    return {"controller": {"adapter": {"type": "http-server", "port": 8080}}}


def _generic(host: str = "10.0.0.5", **extra) -> dict:
    """Build a GenericMachineConfig dict. Any extra kwargs land as top-level
    fields on the machine (user/key/working_dir/...)."""
    return {"type": "generic", "host": host, **extra}


class TestMachineParsing:
    def test_generic_machine_parses(self):
        cfg = ComposeConfig.model_validate({
            **_base(),
            "machines": [{"id": "lab", **_generic()}],
        })
        assert len(cfg.machines) == 1
        machine = cfg.machines[0]
        assert isinstance(machine, GenericMachineConfig)
        assert machine.id == "lab"
        assert machine.type == MachineType.GENERIC
        assert machine.host == "10.0.0.5"
        assert machine.port == 22

    def test_runpod_machine_parses(self):
        cfg = ComposeConfig.model_validate({
            **_base(),
            "machines": [{
                "id": "gpu-pod",
                "type": "runpod",
                "api_key": "rp_xxx",
                "gpu_type": "NVIDIA H100 PCIe",
            }],
        })
        machine = cfg.machines[0]
        assert isinstance(machine, RunPodMachineConfig)
        assert machine.gpu_count == 1
        assert machine.idle_timeout == "15m"

    def test_vastai_machine_parses(self):
        cfg = ComposeConfig.model_validate({
            **_base(),
            "machines": [{
                "id": "vast",
                "type": "vastai",
                "api_key": "vk_xxx",
                "gpu_type": "H100 SXM",
            }],
        })
        machine = cfg.machines[0]
        assert isinstance(machine, VastaiMachineConfig)

    def test_unknown_machine_type_rejected(self):
        with pytest.raises(ValidationError):
            ComposeConfig.model_validate({
                **_base(),
                "machines": [{"id": "x", "type": "kubernetes"}],
            })

    def test_generic_machine_requires_host(self):
        with pytest.raises(ValidationError):
            ComposeConfig.model_validate({
                **_base(),
                "machines": [{"id": "lab", "type": "generic"}],
            })

    def test_machines_default_to_empty_list(self):
        cfg = ComposeConfig.model_validate(_base())
        assert cfg.machines == []


class TestRuntimeRemote:
    def _shell_component(self, remote) -> dict:
        return {
            "id": "c1",
            "type": "shell",
            "runtime": {"type": "process", "remote": remote},
            "actions": [{"id": "__action__", "command": ["echo"]}],
        }

    def test_remote_as_machine_reference_string(self):
        cfg = ComposeConfig.model_validate({
            **_base(),
            "machines": [{"id": "gpu", **_generic("h")}],
            "components": [self._shell_component("gpu")],
        })
        remote = cfg.components[0].runtime.remote
        assert remote == "gpu"

    def test_remote_as_inline_machine(self):
        cfg = ComposeConfig.model_validate({
            **_base(),
            "components": [self._shell_component(_generic(user="hanyeol"))],
        })
        remote = cfg.components[0].runtime.remote
        assert isinstance(remote, GenericMachineConfig)
        assert remote.host == "10.0.0.5"
        assert remote.user == "hanyeol"
        assert remote.id is None

    def test_virtualenv_remote_reference(self):
        cfg = ComposeConfig.model_validate({
            **_base(),
            "machines": [{"id": "gpu", **_generic("h")}],
            "components": [{
                "id": "c1",
                "type": "shell",
                "runtime": {"type": "virtualenv", "path": ".venv", "remote": "gpu"},
                "actions": [{"id": "__action__", "command": ["echo"]}],
            }],
        })
        remote = cfg.components[0].runtime.remote
        assert remote == "gpu"
