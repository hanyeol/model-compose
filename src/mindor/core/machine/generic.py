from __future__ import annotations

from typing import Any, Callable, Dict, Optional, Tuple
from mindor.dsl.schema.machine import GenericMachineConfig
from mindor.core.foundation.package import mindor as mindor_package
from mindor.core.foundation.runtime.ipc_ssh_channel import IpcSshChannel
from mindor.core.foundation.variable.time import parse_time
from mindor.core.runtime.transport.ssh import SshRuntimeTransport
from mindor.core.runtime.shell import CommonShell
from mindor.core.logger import logging
from .common import CommonMachine
import asyncio, sys, time

class GenericMachine(CommonMachine):
    """User-provided machine reached over SSH.

    Peers with ``ManagedMachine`` subclasses under ``MachineService``.
    The machine is addressed directly (no provider API) — the only remote
    work on first ``start`` is uploading the host mindor source to
    ``{working_dir}/.mindor-src/`` and installing bootstrap requirements
    into ``{working_dir}/.site-packages/``. Each ``open_channel`` then
    opens a fresh SSH exec session running the same ``machine.worker``
    module that the in-pod dispatcher spawns for managed machines, so the
    peek + venv-reexec flow is identical on both transports.

    ``stop``/``remove`` are soft: the remote host isn't ours to pause or
    terminate; we only close our transport. The on-disk ``.mindor-src``
    and ``.site-packages`` are left in place so warm reconnects stay
    cheap.
    """
    def __init__(
        self,
        machine_id: str,
        config: GenericMachineConfig,
        worker_module: str,
    ):
        super().__init__(machine_id)

        self.config: GenericMachineConfig = config

        self._transport: SshRuntimeTransport = SshRuntimeTransport(config)
        self._worker_module: str = worker_module
        self._started: bool = False
        self._shell: Optional[CommonShell] = None
        self._python_executable: Optional[str] = None
        self._remote_root: Optional[str] = None

    @property
    def started(self) -> bool:
        return self._started

    @property
    def mindor_src_dir(self) -> str:
        return f"{self._remote_root}/.mindor-src"

    @property
    def venv_dir(self) -> str:
        return f"{self._remote_root}/.venvs"

    @property
    def site_packages_dir(self) -> str:
        return f"{self._remote_root}/.site-packages"

    async def start(self) -> None:
        await self._transport.connect()

        self._shell = await self._transport.resolve_remote_shell()
        self._python_executable = (await self._transport.evaluate_python_expression(
            "python",
            "__import__('sys').executable",
            working_dir=self._transport.working_dir,
        )).strip()
        self._remote_root = self._transport.working_dir or (await self._transport.evaluate_python_expression(
            "python",
            "__import__('os').path.expanduser('~')",
            working_dir=None,
        )).strip()

        host_version = mindor_package.get_version()

        if await self._needs_upload(host_version):
            await self._upload_mindor_source()
            await self._install_bootstrap_requirements()
            await self._write_source_version(host_version)

            logging.info(
                "generic: machine '%s' uploaded mindor source + bootstrap requirements to %s",
                self.machine_id, self._remote_root,
            )
        else:
            logging.info(
                "generic: machine '%s' reusing staged mindor source at %s (version %s)",
                self.machine_id, self.mindor_src_dir, host_version,
            )

        self._started = True

    async def open_channel(self, worker_id: str) -> IpcSshChannel:
        if not self.started:
            raise RuntimeError("GenericMachine.start must run before open_channel")

        # MINDOR_* / PYTHONPATH land first; the user's machine-level
        # ``env`` can shadow them — advanced users can relocate the
        # source/venv root or extend PYTHONPATH at their own risk.
        env: Dict[str, str] = {
            "MINDOR_SRC_DIR": self.mindor_src_dir,
            "MINDOR_VENV_DIR": self.venv_dir,
            "MINDOR_SRC_VERSION": mindor_package.get_version(),
            # PYTHONPATH makes mindor + bootstrap requirements importable in
            # the remote system python without touching its site-packages.
            "PYTHONPATH": f"{self.mindor_src_dir}:{self.site_packages_dir}",
        }

        if self.config.env:
            env.update(self.config.env)

        command = self._shell.launch_module_command(
            self._python_executable,
            self._worker_module,
            env,
            self._transport.working_dir,
        )

        stream = await self._transport.open_channel(
            command,
            stderr_sink=self._build_stderr_forwarder(worker_id),
        )

        return IpcSshChannel(stream)

    async def stop(self) -> None:
        # Remote host is not ours — nothing to pause. Keep the transport open
        # so other components still sharing this machine can issue new
        # ``open_channel`` calls.
        return

    async def remove(self) -> None:
        # Drop our own transport only; leave the staged .mindor-src and
        # .site-packages in place so warm reconnects next session skip the
        # upload path entirely.
        try:
            await self._transport.close()
        except Exception as e:
            logging.warning("generic: machine '%s' transport close failed: %s", self.machine_id, e)

    async def _needs_upload(self, host_version: str) -> bool:
        version_file = f"{self.mindor_src_dir}/.version"
        cmd = f"cat {version_file} 2>/dev/null || true"
        exit_code, stdout, _ = await self._run_exec(cmd)

        if exit_code != 0:
            return True

        return stdout.strip() != host_version

    async def _upload_mindor_source(self) -> None:
        """Extract the host-side mindor source tarball into ``.mindor-src``
        on the remote over a single SSH exec session: pipe the tarball
        into ``tar -xzf -``, close stdin to signal EOF, wait for tar to
        finish."""
        command = (
            f"rm -rf {self.mindor_src_dir} && "
            f"mkdir -p {self.mindor_src_dir} && "
            f"tar -xzf - -C {self.mindor_src_dir}"
        )

        def _upload() -> Tuple[int, str]:
            paramiko_channel = self._transport.client.transport.open_session()

            try:
                paramiko_channel.exec_command(command)

                with mindor_package.package_to_tar() as tar_stream:
                    while True:
                        chunk = tar_stream.read(65536)

                        if not chunk:
                            break

                        paramiko_channel.sendall(chunk)

                # Close stdin to signal EOF to tar; paramiko doesn't send
                # the EOF automatically when the Python side goes away.
                paramiko_channel.shutdown_write()

                while not paramiko_channel.exit_status_ready():
                    time.sleep(0.1)

                stderr = paramiko_channel.recv_stderr(65536).decode("utf-8", errors="replace")

                return paramiko_channel.recv_exit_status(), stderr
            finally:
                paramiko_channel.close()

        exit_code, stderr = await asyncio.to_thread(_upload)

        if exit_code != 0:
            raise RuntimeError(
                f"generic: mindor source upload to '{self.machine_id}' failed "
                f"(exit {exit_code}): {stderr.strip() or '<no stderr>'}"
            )

    async def _install_bootstrap_requirements(self) -> None:
        """Install mindor's runtime requirements + websockets into
        ``.site-packages`` on the remote. The worker runs with ``PYTHONPATH``
        pointing here so these packages resolve without touching the
        remote user's site-packages."""
        requirements_path = f"{self.mindor_src_dir}/mindor/core/runtime/bootstrap/requirements.txt"
        command = (
            f"{self._python_executable} -m pip install --disable-pip-version-check "
            f"--target={self.site_packages_dir} "
            f"websockets -r {requirements_path}"
        )

        exit_code, _, stderr = await self._run_exec(command)

        if exit_code != 0:
            raise RuntimeError(
                f"generic: bootstrap requirements install on '{self.machine_id}' failed "
                f"(exit {exit_code}): {stderr.strip() or '<no stderr>'}"
            )

    async def _write_source_version(self, version: str) -> None:
        """Stamp ``.mindor-src/.version`` with the just-uploaded host
        version so the next ``_needs_upload`` probe can short-circuit."""
        version_file = f"{self.mindor_src_dir}/.version"
        command = f"echo {version} > {version_file}"

        exit_code, _, stderr = await self._run_exec(command)

        if exit_code != 0:
            raise RuntimeError(
                f"generic: writing source version sentinel on '{self.machine_id}' failed "
                f"(exit {exit_code}): {stderr.strip() or '<no stderr>'}"
            )

    async def _run_exec(self, command: str) -> Tuple[int, str, str]:
        """Run ``command`` on a fresh exec channel and wait for its exit
        status. Returns ``(exit_code, stdout, stderr)``. Unlike
        ``SshRuntimeTransport.run_command`` this uses a non-interactive
        session (no PTY) so command output isn't wrapped with shell
        prompts, but also means ``.bashrc`` isn't sourced — pass
        pre-resolved absolute paths for binaries."""
        def _exec() -> Tuple[int, str, str]:
            paramiko_channel = self._transport.client.transport.open_session()

            try:
                paramiko_channel.exec_command(command)

                stdout = bytearray()
                stderr = bytearray()

                while not paramiko_channel.exit_status_ready():
                    while paramiko_channel.recv_ready():
                        stdout.extend(paramiko_channel.recv(65536))

                    while paramiko_channel.recv_stderr_ready():
                        stderr.extend(paramiko_channel.recv_stderr(65536))

                    time.sleep(0.1)

                # Drain whatever landed between the last poll and exit.
                while paramiko_channel.recv_ready():
                    stdout.extend(paramiko_channel.recv(65536))
                while paramiko_channel.recv_stderr_ready():
                    stderr.extend(paramiko_channel.recv_stderr(65536))

                return (
                    paramiko_channel.recv_exit_status(),
                    bytes(stdout).decode("utf-8", errors="replace"),
                    bytes(stderr).decode("utf-8", errors="replace"),
                )
            finally:
                paramiko_channel.close()

        return await asyncio.to_thread(_exec)

    def _build_stderr_forwarder(self, worker_id: str) -> Callable[[bytes], None]:
        """Return a sink that splits remote stderr chunks into lines and
        writes each one to the host's stderr prefixed with ``[worker_id] ``.
        Keeps a buffer across calls so a chunk that lands mid-line doesn't
        emit a truncated entry — the partial tail waits for the next chunk."""
        buffer = bytearray()

        def forward(chunk: bytes) -> None:
            buffer.extend(chunk)

            while True:
                newline_index = buffer.find(b"\n")

                if newline_index == -1:
                    break

                line = bytes(buffer[:newline_index])
                del buffer[:newline_index + 1]
                sys.stderr.write(f"[{worker_id}] {line.decode(errors='replace')}\n")

            sys.stderr.flush()

        return forward
