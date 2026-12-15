from __future__ import annotations

from typing import Any, Dict, Mapping, Optional, Tuple
from abc import abstractmethod
from mindor.dsl.schema.machine import ManagedMachineConfig
from mindor.core.foundation.package import mindor as mindor_package
from mindor.core.foundation.project import get_machine_state_path
from mindor.core.foundation.runtime.ipc_websocket_channel import IpcWebSocketTransport
from mindor.core.foundation.variable.time import parse_time
from mindor.core.logger import logging
from pathlib import Path
from .common import CommonMachine
import asyncio, json, secrets

class ManagedMachine(CommonMachine):
    """Provider-managed pod/instance base: owns one provider resource and
    the in-machine dispatcher running inside it. "Managed" means
    model-compose creates / resumes / pauses / terminates the machine via
    the provider's API — currently RunPod and Vast.ai. A self-managed host
    reached over SSH is ``GenericMachine``, even when it lives on AWS /
    GCP / Azure.

    Lifecycle is driven by ``MachineService`` via refcount —
    ``start`` on first acquire, ``remove`` on last release. Each
    ``open_channel`` call returns a fresh WebSocket transport; the
    dispatcher spawns a subprocess per connection so components inside one
    pod stay process-isolated.

    Subclasses plug in a small set of provider-specific hooks (create
    kwargs, resume/stop/terminate, bootstrap shell wrapping, resource-id
    property, state file name); everything else — claim-or-provision flow,
    upload-and-probe, state file I/O, attach retry, bootstrap env — lives
    here.
    """

    _DEFAULT_WORKSPACE_DIR: str = "/root/.mindor"
    _ATTACH_PROBE_TIMEOUT: float = 10.0

    def __init__(self, machine_id: str, config: ManagedMachineConfig, worker_module: str, verbose: bool = False):
        super().__init__(machine_id)

        self.config: ManagedMachineConfig = config
        self.verbose: bool = verbose

        self._worker_module: str = worker_module
        self._start_timeout: float = parse_time(config.start_timeout)
        self._ping_interval: Optional[float] = parse_time(config.ping_interval) or None
        self._ping_timeout: Optional[float] = parse_time(config.ping_timeout) or None
        self._auth_token: Optional[str] = None
        self._started: bool = False

    @property
    def started(self) -> bool:
        return self._started

    @property
    def resource_name(self) -> str:
        """Provider-side name tag used on create / claim. Prefixed with
        ``mindor-`` so parallel compose projects on the same account don't
        collide with non-mindor pods or each other (the machine_id already
        carries the ``shared-`` vs worker_id disambiguation from the
        service side)."""
        return f"mindor-{self.machine_id}"

    @property
    @abstractmethod
    def resource_id(self) -> Optional[str]:
        """Provider-side identifier (pod id / instance id). ``None`` before
        create or claim completes."""

    @property
    @abstractmethod
    def proxy_http_url(self) -> str:
        """HTTP URL for the one-shot upload server before the dispatcher
        takes over the same port."""

    @property
    @abstractmethod
    def proxy_websocket_url(self) -> str:
        """WebSocket URL for the in-machine dispatcher."""

    async def start(self) -> None:
        """Bring the machine up and verify the dispatcher is serving.
        Callers must gate on ``started`` — invoking twice re-provisions."""
        state = self._load_state()

        if state is not None:
            resource_id, self._auth_token = state

            if not await self._claim(resource_id):
                logging.warning(
                    "%s: recorded %s for machine '%s' is gone; creating a fresh one",
                    self._provider_label, resource_id, self.machine_id,
                )

                await self._provision()
        else:
            await self._provision()

        try:
            await self._resume()
        except self._resume_error_class as e:
            # Resume can fail permanently when the pod's host machine ran out
            # of free GPUs while stopped (reallocated to another user), or on
            # any other provider-side terminal state. Terminate the zombie
            # and create a fresh one — source/deps/model caches live on the
            # network volume, so the new machine reuses them via claim-less
            # bootstrap and warm restart.
            logging.warning(
                "%s: machine '%s' failed to resume %s: %s",
                self._provider_label, self.machine_id, self.resource_id, e,
            )

            logging.warning(
                "%s: terminating %s and provisioning a fresh one for machine '%s'",
                self._provider_label, self.resource_id, self.machine_id,
            )

            await self._remove()
            self._discard_state()

            await self._provision()

        self._started = True

        # Machine may already carry a live dispatcher (claimed from a prior
        # session whose bootstrap finished and whose dispatcher is still
        # listening on worker_port). Probe cheaply before paying the full
        # upload+install path — on hit, the dispatcher owns the port, so an
        # upload POST would come back as a proxy error anyway. The probe
        # transport is thrown away; ``open_channel`` opens a fresh one per
        # caller.
        try:
            probe = await self._attach(timeout=self._ATTACH_PROBE_TIMEOUT)
            await probe.close()

            logging.info(
                "%s: machine '%s' attached to %s without re-bootstrap (dispatcher already serving)",
                self._provider_label, self.machine_id, self.resource_id,
            )

            return
        except TimeoutError:
            # Dispatcher may be dead even though the VM is running — a prior
            # session's dispatcher crashed or was killed, leaving the port
            # bound to nothing. The one-shot upload server also doesn't
            # survive past the dispatcher handoff, so the upload path below
            # would spin forever on connection refused. Restart the VM to
            # re-run ``onstart.sh``, which brings the upload server back up.
            logging.warning(
                "%s: machine '%s' dispatcher on %s did not answer the probe; "
                "restarting to re-run bootstrap",
                self._provider_label, self.machine_id, self.resource_id,
            )
            try:
                await self._pause()
                await self._resume()
            except Exception as e:
                logging.warning(
                    "%s: machine '%s' failed to restart %s: %s; re-provisioning",
                    self._provider_label, self.machine_id, self.resource_id, e,
                )
                await self._remove()
                self._discard_state()
                await self._provision()

        try:
            status = await self._upload_mindor_source(
                url=f"{self.proxy_http_url}/",
                auth_token=self._auth_token,
                timeout=self._start_timeout,
            )

            if status == 304:
                logging.info(
                    "%s: machine '%s' skipped install; %s already has the current `mindor` package",
                    self._provider_label, self.machine_id, self.resource_id,
                )
            else:
                logging.info(
                    "%s: machine '%s' installed `mindor` package on %s",
                    self._provider_label, self.machine_id, self.resource_id,
                )

            probe = await self._attach()
            await probe.close()
        except BaseException:
            # The machine may be RUNNING and burning GPU time; best-effort
            # stop cuts billing while leaving it around for the next
            # start to retry.
            try:
                await self._pause()
            except Exception:
                pass
            raise

    async def open_channel(self, worker_id: str) -> IpcWebSocketTransport:
        """Open a new WebSocket to the dispatcher. Each call returns a new
        transport; the dispatcher spawns one subprocess per connection."""
        return await self._attach()

    async def stop(self) -> None:
        """Pause the machine (billing off, state kept for the next start)."""
        if self.resource_id is not None:
            try:
                await self._pause()
            except Exception as e:
                logging.warning("%s: machine '%s' stop failed: %s", self._provider_label, self.machine_id, e)

    async def remove(self) -> None:
        """Terminate the machine (permanently delete) and discard state."""
        if self.resource_id is None:
            return

        try:
            await self._remove()
        finally:
            self._discard_state()
            self._started = False

    async def _provision(self) -> None:
        """Create a brand-new pod/instance, mint a fresh auth token, and
        persist the pair so the next session can claim it. Used both on
        first-time setup and as the recovery path when a resume fails
        irrecoverably."""
        self._auth_token = secrets.token_urlsafe(32)

        await self._create(
            env=self._build_environment(),
            bootstrap_cmd=self._build_bootstrap(self.config.worker_port),
        )

        self._save_state(self.resource_id, self._auth_token)

        logging.info(
            "%s: machine '%s' provisioned (%s)",
            self._provider_label, self.machine_id, self.resource_id,
        )

    def _build_environment(self) -> Dict[str, str]:
        """Dispatcher + per-component venv environment. Shared keys land
        first; ``_build_environment_extensions`` adds subclass-specific
        tunings (network-volume knobs, etc.); MINDOR_* keys follow; the
        user's ``env:`` override wins over everything — advanced users
        can shadow MINDOR_* at their own risk (e.g. relocating
        ``MINDOR_SRC_DIR`` for a non-standard layout; overriding
        ``MINDOR_WORKER_AUTH_TOKEN`` / ``MINDOR_WORKER_PORT`` breaks the
        host handshake)."""
        workspace_dir = self._workspace_dir()
        env: Dict[str, str] = {
            # HF + mindor caches under workspace root — persistent when
            # a network volume is attached.
            "HF_HOME": f"{workspace_dir}/.cache/huggingface",
            "MINDOR_CACHE_HOME": f"{workspace_dir}/.cache/mindor",

            # Xet high-performance transfer — net wins on cloud providers'
            # fat pipes.
            "HF_XET_HIGH_PERFORMANCE": "1",

            # Driver-triggered installs at runtime target the system/venv
            # interpreter; recent base images mark it externally-managed
            # (PEP 668). Grant pip/uv permission to write to it.
            "PIP_BREAK_SYSTEM_PACKAGES": "1",
            "UV_BREAK_SYSTEM_PACKAGES":  "1",

            # Precompile .pyc at install time so the first import of a
            # freshly installed driver does not block the event loop.
            "UV_COMPILE_BYTECODE": "1",
        }

        env.update(self._build_environment_extensions())

        env.update({
            "MINDOR_WORKER_AUTH_TOKEN": self._auth_token,
            "MINDOR_WORKER_PORT": str(self.config.worker_port),
            "MINDOR_WORKER_PING_INTERVAL": str(self.config.ping_interval),
            "MINDOR_WORKER_PING_TIMEOUT":  str(self.config.ping_timeout),

            # Where the host-shipped mindor source lives on the remote.
            # In-machine per-component venv provisioning installs mindor
            # from here, so the worker's venv runs the same source as the
            # dispatcher.
            "MINDOR_SRC_DIR": f"{self._workspace_dir()}/.mindor-src",

            # Shared venv root for in-machine per-component virtualenv
            # runtimes. Each component's venv_label becomes a subdirectory.
            "MINDOR_VENV_DIR": f"{self._workspace_dir()}/.venvs",

            # Host-side mindor version — the upload server replies 304 to
            # the host when its on-disk cache already matches this value,
            # so the host can skip extract + reinstall on warm restarts.
            "MINDOR_SRC_VERSION": mindor_package.get_version(),
        })

        if self.config.env:
            env.update(self.config.env)

        return env

    def _build_environment_extensions(self) -> Dict[str, str]:
        """Managed-machine env additions. Network-volume knobs only kick
        in when a volume is attached; otherwise this is empty and the base
        env carries everything."""
        env: Dict[str, str] = {}

        if self._network_volume_path is not None:
            # Network-volume filesystems (MooseFS on RunPod, remote block on
            # Vast) have unreliable hardlink support — uv's default
            # hardlink install produces stale file handles mid-write on
            # larger wheels.
            env["UV_LINK_MODE"] = "copy"

            # Xet reconstruction stages its intermediates in TMPDIR and
            # peaks at 1.5-2x the final weight size. Point TMPDIR at the
            # volume so staging has room on large multi-shard checkpoints.
            env["TMPDIR"] = f"{self._workspace_dir()}/tmp"

        return env

    async def _upload_mindor_source(
        self,
        url: str,
        auth_token: str,
        headers: Optional[Mapping[str, str]] = None,
        timeout: float = 60.0,
    ) -> int:
        """Package the host mindor source and POST it to the one-shot
        upload server running on the remote, authenticated via the
        shared bearer token. Attaches ``X-Mindor-Version`` so the
        receiver can respond 304 when its cache already matches — the
        body is still streamed on the wire, but no extract / reinstall
        happens on the remote side. Retries connect-refused / transient
        errors until ``timeout`` is exhausted (the receiver typically
        takes a few seconds after the remote reaches ready to bind its
        port). Returns the HTTP status (200 or 304)."""
        import aiohttp

        headers = {
            "Authorization": f"Bearer {auth_token}",
            "Content-Type": "application/octet-stream",
            "X-Mindor-Version": mindor_package.get_version(),
            **(headers or {}),
        }

        loop = asyncio.get_event_loop()
        deadline = loop.time() + timeout
        attempt = 0

        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=timeout)) as session:
            while True:
                attempt += 1

                try:
                    with mindor_package.package_to_tar() as tar_file:
                        async with session.post(url, data=tar_file, headers=headers) as response:
                            if response.status not in (200, 304):
                                raise RuntimeError(f"source upload to {url} rejected: HTTP {response.status}")

                            return response.status
                except Exception as e:
                    if loop.time() > deadline:
                        raise TimeoutError(
                            f"source upload to {url} did not succeed within {timeout}s: {e}"
                        ) from e

                    await asyncio.sleep(min(10.0, 2.0 * attempt))

    async def _attach(self, timeout: Optional[float] = None) -> IpcWebSocketTransport:
        """Open a new WS to the dispatcher with retry backoff. A remote
        reaches ready well before its bootstrap binds the dispatcher
        port, so the first few connects usually fail. Retry until
        ``timeout`` runs out (defaults to ``start_timeout``). Each
        successful attach returns a new transport — the dispatcher spawns
        one subprocess per connection."""
        if timeout is None:
            timeout = self._start_timeout

        transport = IpcWebSocketTransport(
            url=self.proxy_websocket_url,
            auth_token=self._auth_token,
            connect_timeout=min(60.0, timeout),
            ping_interval=self._ping_interval,
            ping_timeout=self._ping_timeout,
        )

        loop = asyncio.get_event_loop()
        deadline = loop.time() + timeout
        attempt = 0

        while True:
            attempt += 1

            try:
                await transport.connect()
                break
            except Exception as e:
                if loop.time() > deadline:
                    raise TimeoutError(
                        f"machine '{self.machine_id}' dispatcher did not accept websocket "
                        f"connection within {timeout}s: {e}"
                    ) from e

                await asyncio.sleep(min(10.0, 2.0 * attempt))

        return transport

    def _load_state(self) -> Optional[Tuple[str, str]]:
        """Return ``(resource_id, auth_token)`` persisted from a prior
        session, or ``None`` when no prior state exists / the file is
        unreadable."""
        state_file = self._get_state_path()

        if not state_file.exists():
            return None

        try:
            state = json.loads(state_file.read_text())
            return state["resource_id"], state["auth_token"]
        except (OSError, ValueError, KeyError):
            return None

    def _save_state(self, resource_id: str, auth_token: str) -> None:
        """Persist ``(resource_id, auth_token)`` so the next session can
        claim this machine instead of paying the create cost again. 0600
        file perms."""
        state_file = self._get_state_path()
        state_file.parent.mkdir(parents=True, exist_ok=True)
        state_file.write_text(json.dumps({ "resource_id": resource_id, "auth_token": auth_token }))
        state_file.chmod(0o600)

    def _discard_state(self) -> None:
        """Remove the persisted state after the machine is gone."""
        state_file = self._get_state_path()
        state_file.unlink(missing_ok=True)

    def _get_state_path(self) -> Path:
        return get_machine_state_path(self.machine_id) / self._state_filename

    def _workspace_dir(self) -> str:
        """Mindor source + pip cache + site-packages root. Network volume
        mount when linked (persistent), container disk otherwise."""
        return self._network_volume_path or self._DEFAULT_WORKSPACE_DIR

    def _dispatcher_module(self) -> str:
        """Entry module the bootstrap shell execs to start the in-machine
        dispatcher. Subclasses call this in their bootstrap script so the
        exact import path stays encapsulated here."""
        return "mindor.core.machine.dispatcher"

    def _mindor_upload_server_script(self, encode_base64: bool = False) -> str:
        """Return the remote-side single-shot HTTP upload receiver script
        (``machine/bootstrap/upload_server/main.py``) verbatim. The
        bootstrap shell writes this to disk and runs it on the worker
        port to receive ``_upload_mindor_source``'s POST.

        Pass ``encode_base64=True`` to get the script as a base64 string,
        safe to drop into a shell command that would otherwise be broken
        by embedded ``"`` / newlines in the Python source."""
        from importlib.resources import files
        import base64

        package = files("mindor.core.machine.bootstrap.upload_server")
        script_path = package / "main.py"

        script = script_path.read_text()

        if encode_base64:
            return base64.b64encode(script.encode("utf-8")).decode("ascii")

        return script

    @property
    @abstractmethod
    def _provider_label(self) -> str:
        """Provider-type tag used in logs — ``runpod`` / ``vastai``."""

    @property
    @abstractmethod
    def _state_filename(self) -> str:
        """Per-provider state file name under the machine state dir."""

    @property
    @abstractmethod
    def _resume_error_class(self) -> type:
        """Provider error class whose instances trigger terminate+re-provision."""

    @property
    @abstractmethod
    def _network_volume_path(self) -> Optional[str]:
        """Mount path of the attached network volume, or ``None`` when no
        volume is linked. Drives whether the workspace lives on persistent
        storage and whether the uv/tmpdir knobs in
        ``_build_environment_extensions`` kick in."""

    @abstractmethod
    async def _create(self, env: Dict[str, str], bootstrap_cmd: str) -> None:
        """Provision a new pod/instance on the provider and wait for
        RUNNING. Subclass resolves the image from its own config (with
        default fallback) and must set ``self.resource_id`` so the
        state-save that follows has an id to persist."""

    @abstractmethod
    async def _claim(self, resource_id: str) -> bool:
        """Adopt an existing pod/instance by provider id without touching
        the provider beyond a status check. Returns False when the
        resource is no longer discoverable on the account."""

    @abstractmethod
    async def _resume(self) -> None:
        """Flip the machine from STOPPED → RUNNING. No-op when it's already
        running. May raise ``_resume_error_class`` on terminal provider
        states — the caller recovers by terminate + reprovision."""

    @abstractmethod
    async def _pause(self) -> None:
        """Stop the machine (resumable later via ``_resume``)."""

    @abstractmethod
    async def _remove(self) -> None:
        """Terminate / destroy the machine permanently."""

    @abstractmethod
    def _build_bootstrap(self, worker_port: int) -> str:
        """Shell command run as the pod's docker CMD / instance onstart —
        writes the one-shot upload server to disk, runs it on the worker
        port to receive the host-shipped mindor package (or respond 304
        when the cached version already matches), installs the bootstrap
        requirements, then execs the dispatcher on the same port.
        Provider-specific because the surrounding shell framing differs:
        RunPod's ``dockerArgs`` goes through a GraphQL layer that forbids
        embedded ``"`` and ``\\n``, so the whole thing is a single
        ``bash -lc '...'`` string; Vast writes the script to
        ``/root/onstart.sh`` and bashes it directly, which admits
        multi-line ``#!/bin/bash set -e``."""
