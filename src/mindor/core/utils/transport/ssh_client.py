from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Optional, Dict, List, Tuple, Union, Any
from collections.abc import AsyncIterable, AsyncIterator
from enum import Enum
from dataclasses import dataclass
from mindor.core.logger import logging
import asyncio, os, shlex, socket, threading

if TYPE_CHECKING:
    from paramiko.channel import ChannelStdinFile
    import paramiko

class SshAuthType(str, Enum):
    """SSH authentication type"""
    KEYFILE  = "keyfile"
    PASSWORD = "password"

@dataclass
class SshAuthParams:
    """Base SSH authentication parameters"""
    type: SshAuthType

    def to_params(self) -> Dict[str, Any]:
        raise NotImplementedError("Subclasses must implement to_params()")

@dataclass
class SshKeyfileAuthParams(SshAuthParams):
    """SSH keyfile authentication parameters"""
    username: str
    keyfile: str
    passphrase: Optional[str] = None

    def __init__(self, username: str, keyfile: str, passphrase: Optional[str] = None):
        self.type = SshAuthType.KEYFILE
        self.username = username
        self.keyfile = keyfile
        self.passphrase = passphrase

    def to_params(self) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "username": self.username,
            "key_filename": os.path.expanduser(self.keyfile)
        }

        if self.passphrase is not None:
            params["passphrase"] = self.passphrase

        return params

@dataclass
class SshPasswordAuthParams(SshAuthParams):
    """SSH password authentication parameters"""
    username: str
    password: str

    def __init__(self, username: str, password: str):
        self.type = SshAuthType.PASSWORD
        self.username = username
        self.password = password

    def to_params(self) -> Dict[str, Any]:
        return {
            "username": self.username,
            "password": self.password
        }

@dataclass
class SshConnectionParams:
    """SSH connection parameters"""
    host: str
    auth: Union[SshKeyfileAuthParams, SshPasswordAuthParams]
    port: int = 22
    keepalive_interval: int = 0  # Send keepalive every N seconds (0 to disable)

    def to_params(self) -> Dict[str, Any]:
        return {
            "hostname": self.host,
            "port": self.port,
            **self.auth.to_params()
        }

class SshClient:
    def __init__(self, params: SshConnectionParams):
        self.params: SshConnectionParams = params
        self.client: Optional[paramiko.SSHClient] = None
        self.transport: Optional[paramiko.Transport] = None

        self._shutdown_event: Optional[threading.Event] = None
        self._local_forwards: List[socket.socket] = []  # listening sockets, one per start_local_port_forwarding
        self._remote_forwards: Dict[int, Tuple[str, int]] = {}  # bound remote_port -> (local_host, local_port)

    async def __aenter__(self):
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()

    async def connect(self) -> None:
        """Establish SSH connection"""
        import paramiko

        def _connect():
            client = paramiko.SSHClient()
            client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

            logging.debug(f"Connecting to {self.params.host}:{self.params.port}...")
            client.connect(**self.params.to_params())

            # Set keepalive if enabled
            if self.params.keepalive_interval > 0:
                transport = client.get_transport()
                transport.set_keepalive(self.params.keepalive_interval)
                logging.debug(f"SSH keepalive enabled: {self.params.keepalive_interval}s interval")

            logging.debug(f"SSH connection established to {self.params.host}:{self.params.port}")

            return client

        self.client = await asyncio.to_thread(_connect)
        self.transport = self.client.get_transport()

        self._shutdown_event = threading.Event()

    async def run_command(
        self,
        command: List[str],
        stdin: Optional[AsyncIterable[bytes]] = None,
        working_dir: Optional[str] = None,
        env: Optional[Dict[str, str]] = None,
        timeout: Optional[float] = None,
        pty: bool = False,
    ) -> Tuple[bytes, bytes, int]:
        """Execute a command on the remote host and return (stdout, stderr, exit_code).

        argv is joined with shlex.quote; working_dir and env are applied by
        prefixing `cd ... && VAR=... exec ...` since paramiko's exec_command
        runs a single shell command string. `stdin` is an optional async
        byte stream fed to the remote process's standard input. `pty=True`
        allocates a pseudo-terminal, which merges stderr into stdout and
        enables tty-mode output.
        """
        remote_command = self._build_remote_command(command, working_dir, env)
        remote_stdin, remote_stdout, remote_stderr = await asyncio.to_thread(
            self.client.exec_command,
            remote_command,
            timeout=timeout,
            get_pty=pty,
        )

        stdin_feeder = asyncio.create_task(self._feed_remote_stdin(remote_stdin, stdin)) if stdin is not None else None

        try:
            stdout, stderr = await asyncio.gather(
                asyncio.to_thread(remote_stdout.read),
                asyncio.to_thread(remote_stderr.read),
            )

            exit_code = await asyncio.to_thread(remote_stdout.channel.recv_exit_status)
        finally:
            if stdin_feeder is not None and not stdin_feeder.done():
                stdin_feeder.cancel()

                try:
                    await stdin_feeder
                except (asyncio.CancelledError, Exception):
                    pass

        return stdout, stderr, exit_code

    async def stream_command(
        self,
        command: List[str],
        stdin: Optional[AsyncIterable[bytes]] = None,
        working_dir: Optional[str] = None,
        env: Optional[Dict[str, str]] = None,
        timeout: Optional[float] = None,
        pty: bool = False,
        completion: Optional[asyncio.Future] = None,
        cancel_event: Optional[asyncio.Event] = None,
    ) -> AsyncIterator[str]:
        """Yield stdout lines from a remote command as they are produced.

        `timeout` is a per-line idle timeout. `pty=True` sends SIGHUP to the
        remote process on channel close at the cost of merging stderr into
        stdout and tty-mode output. `completion`, when provided, resolves with
        `(exit_code, stderr_bytes)` once the stream drains. `cancel_event`,
        when set, closes the channel from a watcher so readline() returns EOF
        regardless of where the generator is suspended.
        """
        remote_command = self._build_remote_command(command, working_dir, env)
        remote_stdin, remote_stdout, remote_stderr = await asyncio.to_thread(
            self.client.exec_command,
            remote_command,
            timeout=timeout,
            get_pty=pty,
        )

        logging.debug(f"Streaming remote command on {self.params.host}:{self.params.port}: {remote_command}")

        stdin_feeder = asyncio.create_task(self._feed_remote_stdin(remote_stdin, stdin)) if stdin is not None else None
        reached_eof = False

        # Close the remote channel when `cancel_event` fires. paramiko's
        # channel.close() is thread-safe and causes the blocking readline()
        # to return empty, so the loop reaches EOF and the finally runs —
        # regardless of whether the generator is suspended at yield or
        # actively awaiting readline.
        if cancel_event is not None:
            async def _close_channel_on_signal():
                await cancel_event.wait()

                try:
                    await asyncio.to_thread(remote_stdout.channel.close)
                except Exception:
                    pass

            channel_closer = asyncio.create_task(_close_channel_on_signal())
        else:
            channel_closer = None

        try:
            while True:
                line = await asyncio.wait_for(asyncio.to_thread(remote_stdout.readline), timeout=timeout)

                if not line:
                    reached_eof = True
                    break

                yield line
        finally:
            # Close synchronously before any await: this finally may run inside
            # an already-cancelled anyio cancel scope where every await re-raises
            # CancelledError, so an awaited close would never actually run.
            if not reached_eof:
                try:
                    remote_stdout.channel.close()
                except Exception:
                    pass

            if channel_closer is not None and not channel_closer.done():
                channel_closer.cancel()

                try:
                    await channel_closer
                except (asyncio.CancelledError, Exception):
                    pass

            if stdin_feeder is not None and not stdin_feeder.done():
                stdin_feeder.cancel()

                try:
                    await stdin_feeder
                except (asyncio.CancelledError, Exception):
                    pass

            # Best-effort exit-status/stderr reporting; may be cancelled.
            try:
                exit_code = await asyncio.to_thread(remote_stdout.channel.recv_exit_status)
                stderr = await asyncio.to_thread(remote_stderr.read) if reached_eof and exit_code != 0 else b""

                if reached_eof and exit_code != 0:
                    logging.warning(
                        f"Remote command exited with code {exit_code}: {stderr.decode(errors='replace').strip()}"
                    )

                if completion is not None and not completion.done():
                    completion.set_result((exit_code, stderr))
            except (asyncio.CancelledError, Exception):
                pass

    async def start_local_port_forwarding(
        self,
        remote_host: str,
        remote_port: int,
        local_host: str = "127.0.0.1"
    ) -> int:
        """Bind a local TCP listener that tunnels accepted connections to
        ``remote_host:remote_port`` through this SSH transport (equivalent
        to ``ssh -L local_port:remote_host:remote_port``). Returns the OS-
        chosen local port the listener is bound to.

        Each inbound local connection spawns a worker thread that proxies
        bytes between the local socket and a paramiko ``direct-tcpip``
        channel. Shutdown is driven by ``close()`` — it closes the
        listening socket (which unblocks ``accept()``) and sets the shared
        shutdown event so inflight proxy loops exit.
        """
        def _start_forwarding():
            server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server_socket.bind((local_host, 0))
            server_socket.listen(16)

            bound_local_port = server_socket.getsockname()[1]
            self._local_forwards.append(server_socket)

            accept_thread = threading.Thread(
                target=self._accept_local_forward_connections,
                args=(server_socket, remote_host, remote_port),
                daemon=True,
            )
            accept_thread.start()

            logging.debug(
                f"Local port forwarding: {local_host}:{bound_local_port} -> {self.params.host}:{remote_port}"
            )

            return bound_local_port

        return await asyncio.to_thread(_start_forwarding)

    async def start_remote_port_forwarding(
        self,
        remote_port: int,
        local_port: int,
        local_host: str = "127.0.0.1"
    ) -> int:
        """
        Start remote port forwarding

        Args:
            remote_port: Port on the remote SSH server
            local_port: Port on the local machine to forward to
            local_host: Local host address (default: localhost)

        Returns:
            The remote port actually bound (may differ if remote_port was 0)
        """
        def _start_forwarding():
            # Handler fires once per inbound connection on this forward's
            # bound remote port. local_host/local_port are captured from the
            # outer closure — paramiko registers the handler per-port, so
            # it never receives traffic for a different forward.
            def _port_forward_handler(channel, *_):
                forward_thread = threading.Thread(
                    target=self._handle_forward_channel,
                    args=(channel, local_host, local_port),
                    daemon=True
                )
                forward_thread.start()

            bound_remote_port = self.transport.request_port_forward(
                address="0.0.0.0",  # Bind to all interfaces on remote
                port=remote_port,
                handler=_port_forward_handler
            )

            self._remote_forwards[bound_remote_port] = (local_host, local_port)

            logging.debug(
                f"Remote port forwarding: {self.params.host}:{bound_remote_port} -> {local_host}:{local_port}"
            )

            return bound_remote_port

        return await asyncio.to_thread(_start_forwarding)

    async def close(self) -> None:
        """Close SSH connection and stop all port forwarding"""
        if self._shutdown_event:
            self._shutdown_event.set()

        def _close():
            # Unblock any accept() loops before paramiko goes away so the
            # worker threads can observe the shutdown event cleanly.
            for server_socket in self._local_forwards:
                try:
                    server_socket.close()
                except Exception:
                    pass

            # Cancel all remote port forwards
            for remote_port in self._remote_forwards.keys():
                try:
                    self.transport.cancel_port_forward("0.0.0.0", remote_port)
                    logging.debug(f"Cancelled remote port forward on port {remote_port}")
                except Exception as e:
                    logging.warning(f"Error cancelling port forward {remote_port}: {e}")

            if self.client:
                self.client.close()
                logging.debug(f"SSH connection closed to {self.params.host}:{self.params.port}")

        if self.client:
            await asyncio.to_thread(_close)

        self.client = None
        self.transport = None
        self._local_forwards = []
        self._remote_forwards = {}
        self._shutdown_event = None

    def is_connected(self) -> bool:
        """Check if SSH connection is active"""
        return self.client is not None and self.transport is not None and self.transport.is_active()

    def _build_remote_command(
        self,
        command: List[str],
        working_dir: Optional[str],
        env: Optional[Dict[str, str]],
    ) -> str:
        parts: List[str] = []

        if working_dir:
            parts.append(f"cd {self._quote_remote_path(working_dir)} &&")

        if env:
            for name, value in env.items():
                parts.append(f"{name}={shlex.quote(str(value))}")

        parts.append("exec")
        parts.extend(shlex.quote(arg) for arg in command)

        return " ".join(parts)

    async def _feed_remote_stdin(self, stdin: ChannelStdinFile, source: AsyncIterable[bytes]) -> None:
        try:
            async for chunk in source:
                try:
                    await asyncio.to_thread(stdin.write, chunk)
                    await asyncio.to_thread(stdin.flush)
                except (OSError, EOFError):
                    break
        finally:
            try:
                await asyncio.to_thread(stdin.channel.shutdown_write)
            except Exception:
                pass
            try:
                await asyncio.to_thread(stdin.close)
            except Exception:
                pass

    def _accept_local_forward_connections(
        self,
        server_socket: socket.socket,
        remote_host: str,
        remote_port: int,
    ) -> None:
        """Local-forward listener loop: accept local connections and hand
        each to a worker thread that bridges the socket to a paramiko
        direct-tcpip channel."""
        server_socket.settimeout(1.0)

        while self._shutdown_event is not None and not self._shutdown_event.is_set():
            try:
                client_socket, _ = server_socket.accept()
            except socket.timeout:
                continue
            except OSError:
                # server_socket closed by close()
                break

            worker_thread = threading.Thread(
                target=self._bridge_local_forward,
                args=(client_socket, remote_host, remote_port),
                daemon=True,
            )
            worker_thread.start()

    def _bridge_local_forward(
        self,
        local_socket: socket.socket,
        remote_host: str,
        remote_port: int,
    ) -> None:
        """Bridge one locally-accepted connection to a direct-tcpip SSH
        channel targeting ``remote_host:remote_port``. Mirrors
        ``_handle_forward_channel`` in the opposite direction (local ⇆
        remote instead of remote ⇆ local)."""
        import select

        remote_channel = None
        try:
            remote_channel = self.transport.open_channel(
                "direct-tcpip",
                (remote_host, remote_port),
                local_socket.getpeername(),
            )

            while True:
                readable, _, _ = select.select([local_socket, remote_channel], [], [], 1.0)

                if local_socket in readable:
                    data = local_socket.recv(8192)
                    if len(data) == 0:
                        break
                    remote_channel.sendall(data)

                if remote_channel in readable:
                    data = remote_channel.recv(8192)
                    if len(data) == 0:
                        break
                    local_socket.sendall(data)
        except socket.error as e:
            logging.debug(f"Socket error in local forward: {e}")
        except Exception as e:
            logging.debug(f"Error handling local forward connection: {e}")
        finally:
            try:
                local_socket.close()
            except Exception:
                pass
            if remote_channel is not None:
                try:
                    remote_channel.close()
                except Exception:
                    pass

    def _handle_forward_channel(
        self,
        remote_channel: paramiko.Channel,
        local_host: str,
        local_port: int
    ) -> None:
        """Handle a single forwarded connection using select for bidirectional forwarding"""
        import select

        local_socket = None
        try:
            local_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            local_socket.connect((local_host, local_port))

            # Non-blocking bidirectional forwarding using select
            while True:
                # Wait for either socket to have data ready (1 second timeout)
                r, _, _ = select.select([ remote_channel, local_socket ], [], [], 1.0)

                # Forward data from remote to local
                if remote_channel in r:
                    data = remote_channel.recv(8192)
                    if len(data) == 0:
                        break
                    local_socket.sendall(data)

                # Forward data from local to remote
                if local_socket in r:
                    data = local_socket.recv(8192)
                    if len(data) == 0:
                        break
                    remote_channel.sendall(data)

        except socket.error as e:
            logging.debug(f"Socket error in forward: {e}")
        except Exception as e:
            logging.error(f"Error handling forward connection: {e}")
        finally:
            # Clean up connections
            if local_socket:
                try:
                    local_socket.close()
                except Exception:
                    pass
            try:
                remote_channel.close()
            except Exception:
                pass

    def _quote_remote_path(self, path: str) -> str:
        # Preserve a leading `~` / `~user` segment unquoted so the remote login
        # shell performs tilde expansion; quote the rest so spaces and metachars
        # in the path can't break the command.
        if path.startswith("~"):
            head, separator, tail = path.partition("/")

            if separator and tail:
                return head + separator + shlex.quote(tail)

            return head

        return shlex.quote(path)
