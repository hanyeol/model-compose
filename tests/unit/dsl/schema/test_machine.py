"""Unit tests for the ``machines`` schema family and ``runtime.remote``."""

import pytest
from pydantic import ValidationError

from mindor.dsl.schema.compose import ComposeConfig
from mindor.dsl.schema.machine import (
    MachineType,
    SshMachineConfig,
    RunPodMachineConfig,
    VastaiMachineConfig,
)
from mindor.dsl.schema.runtime import RemoteTransportConfig


def _base() -> dict:
    return {"controller": {"adapter": {"type": "http-server", "port": 8080}}}


class TestMachineParsing:
    def test_ssh_machine_parses(self):
        cfg = ComposeConfig.model_validate({
            **_base(),
            "machines": [{"id": "lab", "type": "ssh", "host": "10.0.0.5"}],
        })
        assert len(cfg.machines) == 1
        machine = cfg.machines[0]
        assert isinstance(machine, SshMachineConfig)
        assert machine.id == "lab"
        assert machine.type == MachineType.SSH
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

    def test_shortform_string_inflates_to_machine_ref(self):
        cfg = ComposeConfig.model_validate({
            **_base(),
            "machines": [{"id": "gpu", "type": "ssh", "host": "h"}],
            "components": [self._shell_component("gpu")],
        })
        remote = cfg.components[0].runtime.remote
        assert isinstance(remote, RemoteTransportConfig)
        assert remote.machine == "gpu"

    def test_longform_with_string_machine(self):
        cfg = ComposeConfig.model_validate({
            **_base(),
            "machines": [{"id": "gpu", "type": "ssh", "host": "h"}],
            "components": [self._shell_component({
                "machine": "gpu",
                "connect_timeout": 5.0,
            })],
        })
        remote = cfg.components[0].runtime.remote
        assert remote.machine == "gpu"
        assert remote.connect_timeout == 5.0

    def test_longform_with_inline_machine(self):
        cfg = ComposeConfig.model_validate({
            **_base(),
            "components": [self._shell_component({
                "machine": {"type": "ssh", "host": "10.0.0.5", "user": "hanyeol"},
            })],
        })
        remote = cfg.components[0].runtime.remote
        machine = remote.machine
        assert isinstance(machine, SshMachineConfig)
        assert machine.host == "10.0.0.5"
        assert machine.user == "hanyeol"
        assert machine.id is None

    def test_virtualenv_remote_shortform(self):
        cfg = ComposeConfig.model_validate({
            **_base(),
            "machines": [{"id": "gpu", "type": "ssh", "host": "h"}],
            "components": [{
                "id": "c1",
                "type": "shell",
                "runtime": {"type": "virtualenv", "path": ".venv", "remote": "gpu"},
                "actions": [{"id": "__action__", "command": ["echo"]}],
            }],
        })
        remote = cfg.components[0].runtime.remote
        assert remote.machine == "gpu"
