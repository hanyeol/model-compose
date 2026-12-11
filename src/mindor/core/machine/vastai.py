from __future__ import annotations

from typing import Any, Dict, Optional
from mindor.dsl.schema.machine import VastaiMachineConfig
from mindor.core.foundation.variable.time import parse_time
from mindor.core.utils.transport.vastai_client import VastaiClient, VastaiClientParams, VastaiError
from mindor.core.logger import logging
from .managed import ManagedMachine

class VastaiMachine(ManagedMachine):
    """Managed-machine + in-instance dispatcher driver for a Vast.ai GPU
    instance.

    Common lifecycle (claim/provision/probe/upload/attach, state file I/O,
    env building) lives in ``ManagedMachine``; this class wires in the
    Vast.ai-specific bits: ``VastaiClient`` calls, instance-id property,
    multi-line ``onstart_cmd`` bootstrap."""
    config: VastaiMachineConfig

    def __init__(self, machine_id: str, config: VastaiMachineConfig, worker_module: str, verbose: bool = False):
        super().__init__(machine_id, config, worker_module, verbose)

        self._client: VastaiClient = VastaiClient(self._build_client_params(config))
        self._instance_id: Optional[str] = None
        self._instance: Optional[Dict[str, Any]] = None

    @property
    def resource_id(self) -> Optional[str]:
        return self._instance_id

    @property
    def proxy_websocket_url(self) -> str:
        host, port = self._client.extract_port_mapping(self._instance, self.config.worker_port)

        return f"ws://{host}:{port}"

    @property
    def proxy_http_url(self) -> str:
        host, port = self._client.extract_port_mapping(self._instance, self.config.worker_port)

        return f"http://{host}:{port}"

    @property
    def cost_per_hr(self) -> Optional[float]:
        cost = self._instance.get("dph_total") if self._instance is not None else None

        if isinstance(cost, str):
            try:
                return float(cost)
            except ValueError:
                return None

        return cost

    @property
    def _network_volume_path(self) -> Optional[str]:
        return self.config.volume_mount_path if self.config.network_volume_id else None

    @property
    def _provider_label(self) -> str:
        return "vastai"

    @property
    def _state_filename(self) -> str:
        return "vastai.json"

    @property
    def _resume_error_class(self) -> type:
        return VastaiError

    async def _create(self, env: Dict[str, str], bootstrap_cmd: str) -> None:
        self._instance_id = await self._client.create_instance(
            label=self.resource_name,
            image=self.config.image or "pytorch/pytorch:2.13.0-cuda13.2-cudnn9-runtime",
            env=env,
            onstart_cmd=bootstrap_cmd,
        )
        self._instance = await self._client.wait_until_running(self._instance_id)

        logging.info("vastai: instance %s created (cost=%s/hr)", self._instance_id, self.cost_per_hr)

    async def _claim(self, resource_id: str) -> bool:
        try:
            instance = await self._client.get_instance(resource_id)
        except Exception:
            return False

        if instance is None:
            return False

        self._instance_id = resource_id
        self._instance = instance

        logging.info("vastai: instance %s claimed", self._instance_id)

        return True

    async def _resume(self) -> None:
        # Re-query the account before deciding so manual state changes made
        # via the Vast.ai console (stop/resume between sessions) are picked
        # up — ``start_instance`` on an already running instance can error
        # on some Vast.ai backends.
        self._instance = await self._client.get_instance(self._instance_id)

        if self._is_running(self._instance):
            return

        await self._client.start_instance(self._instance_id)
        self._instance = await self._client.wait_until_running(self._instance_id)

        logging.info("vastai: instance %s resumed (cost=%s/hr)", self._instance_id, self.cost_per_hr)

    async def _pause(self) -> None:
        await self._client.stop_instance(self._instance_id)
        self._instance = await self._client.wait_until_stopped(self._instance_id)

        logging.info("vastai: instance %s stopped", self._instance_id)

    async def _remove(self) -> None:
        await self._client.destroy_instance(self._instance_id)

        logging.info("vastai: instance %s destroyed", self._instance_id)

        self._instance_id = None
        self._instance = None

    def _build_bootstrap(self, worker_port: int) -> str:
        """Bash script Vast writes to ``/root/onstart.sh`` and bashes after
        container start. Returned as a raw multi-line script body — no
        ``bash -lc '...'`` wrapper: Vast's SSH runtype hands this file to
        bash itself; a self-wrapping ``bash -lc`` would double-shell the
        command and collide with Vast's own argv handling."""
        upload_server_script = self._mindor_upload_server_script(encode_base64=True)

        workspace_dir  = self._workspace_dir()
        pip_cache_dir  = f"{workspace_dir}/.pip-cache"
        mindor_src_dir = f"{workspace_dir}/.mindor-src"
        site_pkgs_dir  = f"{workspace_dir}/.site-packages"

        return (
            "#!/bin/bash\n"
            "set -e\n"

            "(command -v ffmpeg >/dev/null 2>&1) || "
            "(apt-get update && apt-get install -y --no-install-recommends ffmpeg)\n"

            f"mkdir -p {pip_cache_dir} {mindor_src_dir} {site_pkgs_dir}\n"
            f"export PIP_CACHE_DIR={pip_cache_dir}\n"

            f"echo {upload_server_script} | base64 -d > /tmp/upload_server.py\n"
            "set +e\n"
            f"python3 /tmp/upload_server.py --port {worker_port} --upload-path {mindor_src_dir}\n"
            "server_rc=$?\n"
            "set -e\n"

            "if [ $server_rc -eq 0 ]; then\n"
            f"  pip install --upgrade --target={site_pkgs_dir} "
            f"websockets -r {mindor_src_dir}/mindor/core/runtime/bootstrap/requirements.txt\n"
            f"  echo $MINDOR_SRC_VERSION > {mindor_src_dir}/.version\n"
            "elif [ $server_rc -ne 10 ]; then\n"
            "  exit $server_rc\n"
            "fi\n"

            f"export PYTHONPATH={mindor_src_dir}:{site_pkgs_dir}:$PYTHONPATH\n"
            f"exec python -m {self._dispatcher_module()} --port {worker_port} "
            f"--worker-module {self._worker_module}\n"
        )

    @staticmethod
    def _build_client_params(config: VastaiMachineConfig) -> VastaiClientParams:
        return VastaiClientParams(
            api_key=config.api_key,
            gpu_type=config.gpu_type,
            gpu_count=config.gpu_count,
            cloud_type=config.cloud_type,
            max_price=config.max_price,
            container_disk_gb=config.container_disk_gb,
            network_volume_id=config.network_volume_id,
            volume_mount_path=config.volume_mount_path,
            worker_port=config.worker_port,
            start_timeout=parse_time(config.start_timeout),
            stop_timeout=parse_time(config.stop_timeout),
        )

    @staticmethod
    def _is_running(instance: Dict[str, Any]) -> bool:
        return instance.get("actual_status") == "running"
