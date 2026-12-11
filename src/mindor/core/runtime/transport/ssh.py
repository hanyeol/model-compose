from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable, Optional, Dict, Union

if TYPE_CHECKING:
    import paramiko
from mindor.dsl.schema.machine import GenericMachineConfig
from mindor.core.foundation.variable.time import parse_time
from mindor.core.utils.transport.ssh_client import (
    SshClient,
    SshConnectionParams,
    SshKeyfileAuthParams,
    SshPasswordAuthParams,
)
from mindor.core.utils.streams.ssh_channel import SshChannelStream
from mindor.core.runtime.shell import CommonShell, PosixShell, WindowsShell
from .common import CommonRuntimeTransport
import asyncio, re, socket, uuid

class SshRuntimeTransport(CommonRuntimeTransport):
    """Owns one SSH connection used by a remote-capable runtime manager.

    ``config`` is the ``GenericMachineConfig`` of the target host — host /
    auth / keepalive all live on the machine config directly.

    Lifecycle:
        transport = SshRuntimeTransport(config)
        await transport.connect()
        channel = await transport.open_channel(cmd, env=...)
        ...
        await transport.close()
    """
    config: GenericMachineConfig

    def __init__(self, config: GenericMachineConfig):
        super().__init__(config)

        self._client: Optional[SshClient] = SshClient(self._build_connection_params())
        self._working_dir: Optional[str] = None
        self._python_executable: Optional[str] = None
        self._connected: bool = False

    @property
    def host(self) -> str:
        return self.config.host

    @property
    def working_dir(self) -> Optional[str]:
        return self._working_dir

    @property
    def client(self) -> SshClient:
        if self._client is None:
            raise RuntimeError("SshRuntimeTransport is closed")

        return self._client

    async def connect(self) -> None:
        # Idempotent so the transport can be shared across components: a
        # second caller finds it already connected and skips the TCP + auth
        # + working_dir handshake.
        if self._connected:
            return

        await self.client.connect()

        if self.config.working_dir:
            self._working_dir = await self._resolve_working_dir(self.config.working_dir)

        self._connected = True

    async def resolve_remote_path(self, path: str) -> str:
        """Expand a leading ``~`` and canonicalize ``path`` against the
        remote filesystem.

        Pre-resolution is required because downstream shell helpers wrap
        paths in ``shlex.quote`` / PowerShell single quotes, which suppress
        the remote shell's own tilde expansion — a quoted ``'~/foo'``
        reaches bash literally and gets a ``~`` directory created for it.
        """
        return (await self.evaluate_python_expression(
            "python",
            f"__import__('pathlib').Path({path!r}).expanduser().resolve()",
            working_dir=self.working_dir,
        )).strip()

    async def resolve_remote_shell(self) -> CommonShell:
        """Pick a shell dialect by asking the remote python which OS it is on.

        Probing through python keeps the wire shell-neutral — we do not yet
        know whether the remote login shell is bash or PowerShell.
        """
        system = (await self.evaluate_python_expression(
            "python",
            "__import__('platform').system()",
            working_dir=self.working_dir,
        )).strip()

        if system == "Windows":
            return WindowsShell()

        return PosixShell()

    async def open_channel(
        self,
        command: str,
        env: Optional[Dict[str, str]] = None,
        stderr_sink: Optional[Callable[[bytes], Any]] = None,
    ) -> SshChannelStream:
        """Run ``command`` on a fresh exec channel over the shared transport.

        ``env`` goes through SSH's ``env`` request, which OpenSSH silently
        drops for anything not whitelisted in ``AcceptEnv`` — prefix
        ``VAR=value`` inline when the variables must actually land.

        ``stderr_sink`` is handed through to ``SshChannelStream`` so the
        caller can observe the remote's stderr. The stream always drains
        stderr in the background to keep the remote from blocking on a
        full buffer — a missing sink just discards the chunks.
        """
        def _open() -> paramiko.Channel:
            channel = self.client.transport.open_session()

            if env:
                for name, value in env.items():
                    try:
                        channel.update_environment({ name: value })
                    except Exception:
                        pass

            channel.exec_command(command)

            return channel

        return SshChannelStream(await asyncio.to_thread(_open), stderr_sink=stderr_sink)

    async def run_command(
        self,
        command: str,
        working_dir: Optional[str] = None,
        timeout: float = 10.0,
    ) -> str:
        """Run ``command`` under the user's interactive shell and return its
        stdout with PTY noise stripped.

        The interactive shell is required so ``.bashrc`` / ``$PROFILE``,
        pyenv init, conda hooks etc. are sourced — a plain
        ``exec_command`` would skip them. ``echo`` sentinels delimit the
        real stdout because ``echo`` behaves identically in bash and
        PowerShell.
        """
        sentinel = "MINDOR_" + uuid.uuid4().hex
        wrapped_command = f'echo {sentinel}; {command}; echo {sentinel}'

        # Match the ``echo`` output of ``<sentinel>\n<stdout>\n<sentinel>``
        # and reject the PTY-echoed input line, which has ``;`` wedged
        # against the sentinel instead of a bare newline.
        pattern = re.compile(
            r'(?:^|\r|\n)' + re.escape(sentinel) + r'\r?\n([\s\S]*?)(?:^|\r|\n)' + re.escape(sentinel) + r'\r?\n',
            re.MULTILINE,
        )

        return await self._capture_matched_output(wrapped_command, pattern, working_dir, timeout, command)

    async def evaluate_python_expression(
        self,
        executable: str,
        expression: str,
        working_dir: Optional[str] = None,
        timeout: float = 10.0,
    ) -> str:
        """Evaluate ``expression`` in a remote python and return ``str()``
        of the result.

        The script is base64-wrapped so arbitrary quoting and shell
        metacharacters inside ``expression`` reach python untouched by
        either the host or the remote shell.

        When ``executable`` is the generic ``"python"`` / ``"python3"``
        name, the actual binary is resolved once via
        ``_resolve_python_executable`` and cached. Pass a full path to
        skip the resolution probe.
        """
        if executable in ("python", "python3"):
            executable = await self._resolve_python_executable(working_dir, timeout)

        return await self._run_python_expression(executable, expression, working_dir, timeout)

    async def _resolve_python_executable(
        self,
        working_dir: Optional[str],
        timeout: float,
    ) -> str:
        """Probe the remote for a working python binary and cache the first winner.

        Tries ``python3`` first (modern POSIX default — Ubuntu without
        ``python-is-python3`` has no ``python``) and falls back to
        ``python`` (Windows installers, legacy systems).
        """
        if self._python_executable is None:
            last_error: Optional[Exception] = None

            for candidate in ("python3", "python"):
                try:
                    await self._run_python_expression(candidate, "1", working_dir, timeout)
                except RuntimeError as e:
                    last_error = e
                    continue

                self._python_executable = candidate
                return candidate

            raise RuntimeError(f"could not find a working python on remote: {last_error}")

        return self._python_executable

    async def _run_python_expression(
        self,
        executable: str,
        expression: str,
        working_dir: Optional[str],
        timeout: float,
    ) -> str:
        import base64

        sentinel = "MINDOR_" + uuid.uuid4().hex
        script = f'print("{sentinel}" + str({expression}) + "{sentinel}")'
        encoded_script = base64.b64encode(script.encode()).decode()
        command = f'{executable} -c "exec(__import__(\'base64\').b64decode(\'{encoded_script}\').decode())"'

        # Match the python echo of ``<sentinel><path><sentinel>`` and reject
        # the command-line echo, which has ``"`` around the sentinel literal.
        pattern = re.compile(re.escape(sentinel) + r'([^"\r\n]+?)' + re.escape(sentinel))

        return await self._capture_matched_output(command, pattern, working_dir, timeout, expression)

    async def close(self) -> None:
        if self._client is None:
            return

        try:
            await self._client.close()
        finally:
            self._client = None
            self._connected = False

    async def _resolve_working_dir(self, working_dir: str) -> str:
        """Resolve ``working_dir`` to an absolute path via ``cd; pwd``.

        A bare relative path like ``workdir/foo`` is anchored at the
        remote user's home (``~/workdir/foo``) rather than whatever
        directory the login shell happens to start in — so
        ``~/workdir/foo`` and ``workdir/foo`` resolve identically.

        ``mkdir -p`` precedes ``cd`` so the dir can be a fresh workspace
        (first run creates it); without it, ``cd`` prints its error to
        stderr which the PTY merges into stdout and corrupts the result.

        Cannot go through ``resolve_remote_path`` because that helper
        invokes ``python``, and a remote using ``pyenv local`` scoped to
        the working_dir itself would have no ``python`` on PATH until we
        ``cd`` there — which is what this call is for.
        """
        if not working_dir.startswith(("/", "~")):
            working_dir = f"~/{working_dir}"

        return (await self.run_command(f"mkdir -p {working_dir} && cd {working_dir} && pwd")).strip()

    async def _capture_matched_output(
        self,
        command: str,
        pattern: re.Pattern[str],
        working_dir: Optional[str],
        timeout: float,
        label: str,
    ) -> str:
        def _run() -> str:
            channel = self.client.transport.open_session()

            # Width must be wide enough to hold our command on a single row:
            # readline / linenoise wrap at the pty's reported column count and
            # inject bare \r bytes mid-line when they do, which corrupts the
            # quoting of our python -c script.
            channel.get_pty(term="dumb", width=4096, height=24)
            channel.invoke_shell()
            channel.settimeout(timeout)

            try:
                if working_dir:
                    channel.sendall(f"cd {working_dir}\n".encode())

                channel.sendall((command + "\n").encode())
                channel.sendall(b"exit\n")

                buffer = bytearray()

                try:
                    while True:
                        chunk = channel.recv(65536)

                        if not chunk:
                            break

                        buffer.extend(chunk)

                        match = pattern.search(buffer.decode(errors="replace"))

                        if match:
                            return match.group(1).strip()
                except socket.timeout:
                    pass

                raise RuntimeError(f"could not capture remote command output: {label}")
            finally:
                try:
                    channel.close()
                except Exception:
                    pass

        return await asyncio.to_thread(_run)

    def _build_connection_params(self) -> SshConnectionParams:
        return SshConnectionParams(
            host=self.config.host,
            port=self.config.port,
            auth=self._build_auth_params(),
            keepalive_interval=int(parse_time(self.config.keepalive_interval)),
        )

    def _build_auth_params(self) -> Union[SshKeyfileAuthParams, SshPasswordAuthParams]:
        if self.config.key:
            return SshKeyfileAuthParams(
                username=self.config.user or "",
                keyfile=self.config.key,
                passphrase=self.config.key_passphrase,
            )

        if self.config.password is not None:
            return SshPasswordAuthParams(
                username=self.config.user or "",
                password=self.config.password,
            )

        raise ValueError(
            "SSH remote transport requires either `key` or `password`; "
            "SSH agent / default-key fallback is not supported yet."
        )

