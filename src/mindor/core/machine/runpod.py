from __future__ import annotations

from typing import Any, Dict, Optional
from mindor.dsl.schema.machine import RunPodMachineConfig
from mindor.core.foundation.variable.time import parse_time
from mindor.core.utils.transport.runpod_client import RunPodClient, RunPodClientParams, RunPodError
from mindor.core.logger import logging
from .managed import ManagedMachine

class RunPodMachine(ManagedMachine):
    """Managed-machine + in-pod dispatcher driver for a RunPod GPU pod.

    Common lifecycle (claim/provision/probe/upload/attach, state file I/O,
    env building) lives in ``ManagedMachine``; this class wires in the
    RunPod-specific bits: ``RunPodClient`` calls, pod-id property, GraphQL-
    safe ``docker_args`` bootstrap wrapping."""
    config: RunPodMachineConfig

    def __init__(self, machine_id: str, config: RunPodMachineConfig, worker_module: str, verbose: bool = False):
        super().__init__(machine_id, config, worker_module, verbose)

        self._client: RunPodClient = RunPodClient(self._build_client_params(config))
        self._pod_id: Optional[str] = None
        self._pod: Optional[Dict[str, Any]] = None

    @property
    def resource_id(self) -> Optional[str]:
        return self._pod_id

    @property
    def proxy_websocket_url(self) -> str:
        return f"wss://{self._pod_id}-{self.config.worker_port}.proxy.runpod.net"

    @property
    def proxy_http_url(self) -> str:
        return f"https://{self._pod_id}-{self.config.worker_port}.proxy.runpod.net"

    @property
    def cost_per_hr(self) -> Optional[float]:
        cost = self._pod.get("costPerHr") if self._pod is not None else None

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
        return "runpod"

    @property
    def _state_filename(self) -> str:
        return "runpod.json"

    @property
    def _resume_error_class(self) -> type:
        return RunPodError

    async def _create(self, env: Dict[str, str], bootstrap_cmd: str) -> None:
        self._pod_id = await self._client.create_pod(
            name=self.resource_name,
            image=self.config.image or "pytorch/pytorch:2.13.0-cuda13.2-cudnn9-runtime",
            env=env,
            docker_args=bootstrap_cmd,
        )
        self._pod = await self._client.wait_until_running(self._pod_id)

        logging.info("runpod: pod %s created (cost=%s/hr)", self._pod_id, self.cost_per_hr)

    async def _claim(self, resource_id: str) -> bool:
        try:
            pod = await self._client.get_pod(resource_id)
        except Exception:
            return False

        if pod is None:
            return False

        self._pod_id = resource_id
        self._pod = pod

        logging.info("runpod: pod %s claimed", self._pod_id)

        return True

    async def _resume(self) -> None:
        # Re-query the account before deciding so manual state changes made
        # via the RunPod console (stop/resume between sessions) are picked
        # up — `resume_pod` on an already running pod can error on some
        # RunPod backends.
        self._pod = await self._client.get_pod(self._pod_id)

        if self._is_running(self._pod):
            return

        await self._client.resume_pod(self._pod_id)
        self._pod = await self._client.wait_until_running(self._pod_id)

        logging.info("runpod: pod %s resumed (cost=%s/hr)", self._pod_id, self.cost_per_hr)

    async def _pause(self) -> None:
        await self._client.stop_pod(self._pod_id)
        self._pod = await self._client.wait_until_stopped(self._pod_id)

        logging.info("runpod: pod %s stopped", self._pod_id)

    async def _remove(self) -> None:
        await self._client.terminate_pod(self._pod_id)

        logging.info("runpod: pod %s terminated", self._pod_id)

        self._pod_id = None
        self._pod = None

    def _build_bootstrap(self, worker_port: int) -> str:
        """Pod docker CMD. No embedded ``"``: RunPod's GraphQL layer wraps
        ``dockerArgs`` in double quotes without escaping, so any ``"`` here
        would terminate the GraphQL string. Encode the upload-server
        script in base64 so it travels through the outer shell quoting and
        the GraphQL layer intact."""
        upload_server_script = self._mindor_upload_server_script(encode_base64=True)

        workspace_dir  = self._workspace_dir()
        pip_cache_dir  = f"{workspace_dir}/.pip-cache"
        mindor_src_dir = f"{workspace_dir}/.mindor-src"
        site_pkgs_dir  = f"{workspace_dir}/.site-packages"

        return (
            "bash -lc '"

            # Ensure ffmpeg is on PATH (model components routinely need it).
            "(command -v ffmpeg >/dev/null 2>&1) || "
            "(apt-get update && apt-get install -y --no-install-recommends ffmpeg) && "

            f"mkdir -p {pip_cache_dir} {mindor_src_dir} {site_pkgs_dir} && "
            f"export PIP_CACHE_DIR={pip_cache_dir} && "

            f"echo {upload_server_script} | base64 -d > /tmp/upload_server.py && "
            f"python3 /tmp/upload_server.py --port {worker_port} --upload-path {mindor_src_dir}; "

            # Branch on the server's exit code: new source → reinstall pip
            # deps and only then stamp .version (so a mid-install crash
            # does not look like a cache hit on the next launch); cache
            # hit → skip reinstall; any other code → abort.
            f"server_rc=$?; "
            f"if [ $server_rc -eq 0 ]; then "
            f"pip install --upgrade --target={site_pkgs_dir} "
            f"websockets -r {mindor_src_dir}/mindor/core/runtime/bootstrap/requirements.txt && "
            f"echo $MINDOR_SRC_VERSION > {mindor_src_dir}/.version; "
            f"elif [ $server_rc -ne 10 ]; then exit $server_rc; "
            f"fi && "

            f"export PYTHONPATH={mindor_src_dir}:{site_pkgs_dir}:$PYTHONPATH && "
            f"exec python -m {self._dispatcher_module()} --port {worker_port} "
            f"--worker-module {self._worker_module}"
            "'"
        )

    @staticmethod
    def _build_client_params(config: RunPodMachineConfig) -> RunPodClientParams:
        return RunPodClientParams(
            api_key=config.api_key,
            gpu_type=config.gpu_type,
            gpu_count=config.gpu_count,
            cloud_type=config.cloud_type,
            data_center_id=config.data_center_id,
            container_disk_gb=config.container_disk_gb,
            network_volume_id=config.network_volume_id,
            volume_mount_path=config.volume_mount_path,
            worker_port=config.worker_port,
            start_timeout=parse_time(config.start_timeout),
            stop_timeout=parse_time(config.stop_timeout),
        )

    @staticmethod
    def _is_running(pod: Dict[str, Any]) -> bool:
        status = pod.get("desiredStatus") or pod.get("status")

        return status == "RUNNING"
