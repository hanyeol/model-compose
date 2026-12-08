from typing import Optional, Dict, List, Any, Union, Tuple
from collections.abc import AsyncIterator
from mindor.dsl.schema.component import SshShellComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import SshShellActionConfig
from mindor.dsl.schema.transport.ssh import SshAuthType, SshConnectionConfig
from mindor.core.foundation.variable.time import parse_time
from mindor.core.foundation.cancellation import CancellationToken, wait_until_cancelled
from mindor.core.utils.transport.ssh_client import (
    SshAuthParams,
    SshClient,
    SshConnectionParams,
    SshKeyfileAuthParams,
    SshPasswordAuthParams,
)
from mindor.core.logger import logging
from ..base import ShellDriver, ShellDriverType, register_shell_driver
from ..base import ComponentActionContext
from .common import ShellAction
import asyncio

class SshShellAction(ShellAction):
    config: SshShellActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: SshShellActionConfig,
        base_dir: Optional[str],
        env: Optional[Dict[str, str]],
        client: SshClient,
    ):
        super().__init__(owner, config, base_dir, env)

        self.client: SshClient = client

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        pty = await context.render_variable(self.config.pty)

        params.update({
            "pty": pty
        })

        return params

    async def _run_command(
        self,
        command: List[str],
        *,
        stdin: Any,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        stdin = self._as_stdin_stream(stdin) if stdin is not None else None

        logging.debug("[shell] Running remote command: %s (cwd: %s)", " ".join(command), params["working_dir"])

        stdout, stderr, exit_code = await self.client.run_command(
            command,
            stdin=stdin,
            working_dir=params["working_dir"] or None,
            env=params["env"],
            timeout=params["timeout"],
            pty=params["pty"],
        )
        stdout = stdout.decode().strip()
        stderr = stderr.decode().strip()

        logging.debug("[shell] Remote command exited with code %d", exit_code)

        self._evaluate_exit_code(
            command,
            exit_code,
            stderr,
            params["success_when"],
            params["fail_when"]
        )

        return {
            "stdout": stdout,
            "stderr": stderr,
            "exit_code": exit_code,
        }

    async def _stream_command(
        self,
        command: List[str],
        *,
        stdin: Any,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> AsyncIterator[str]:
        stdin = self._as_stdin_stream(stdin) if stdin is not None else None

        logging.debug("[shell] Streaming remote command: %s (cwd: %s)", " ".join(command), params["working_dir"])

        completion: asyncio.Future = asyncio.get_running_loop().create_future()
        stream = self.client.stream_command(
            command,
            stdin=stdin,
            working_dir=params["working_dir"] or None,
            env=params["env"],
            timeout=params["timeout"],
            pty=params["pty"],
            completion=completion,
        )

        # Watch the cancellation token and cancel our own task when it fires;
        # cancelling the pending await exits the `async for` and `stream.aclose()`
        # runs in the enclosing finally, which closes the remote channel.
        if cancellation_token is not None:
            consumer_task = asyncio.current_task()

            async def _cancel_consumer_on_signal():
                await wait_until_cancelled(cancellation_token)
                consumer_task.cancel()

            cancel_watcher = asyncio.create_task(_cancel_consumer_on_signal())
        else:
            cancel_watcher = None

        try:
            async for line in stream:
                yield line
        except asyncio.CancelledError:
            if cancellation_token is None or not cancellation_token.is_cancelled():
                raise
        finally:
            if cancel_watcher is not None and not cancel_watcher.done():
                cancel_watcher.cancel()

                try:
                    await cancel_watcher
                except (asyncio.CancelledError, Exception):
                    pass

            await stream.aclose()

        if completion.done() and (cancellation_token is None or not cancellation_token.is_cancelled()):
            exit_code, stderr = completion.result()
            self._evaluate_exit_code(
                command,
                exit_code,
                stderr.decode(errors="replace").strip(),
                params["success_when"],
                params["fail_when"]
            )

    def _resolve_working_directory(self, working_dir: Optional[str]) -> str:
        # Remote paths are interpreted by the login shell; no local expansion.
        if working_dir and self.base_dir and not working_dir.startswith("/"):
            return f"{self.base_dir.rstrip('/')}/{working_dir}"

        return working_dir or self.base_dir or ""

@register_shell_driver(ShellDriverType.SSH)
class SshShellDriver(ShellDriver):
    config: SshShellComponentConfig

    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.client: Optional[SshClient] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [ "paramiko" ]

    async def _setup(self) -> None:
        if self.config.manage.scripts.install:
            async with self._create_client() as client:
                for command in self.config.manage.scripts.install:
                    await client.run_command(command, self.config.manage.working_dir, self.config.manage.env)

    async def _teardown(self) -> None:
        if self.config.manage.scripts.clean:
            async with self._create_client() as client:
                for command in self.config.manage.scripts.clean:
                    await client.run_command(command, self.config.manage.working_dir, self.config.manage.env)

    async def _start(self) -> None:
        self.client = self._create_client()
        await self.client.connect()

        await super()._start()

    async def _stop(self) -> None:
        await super()._stop()

        if self.client is not None:
            try:
                await self.client.close()
            finally:
                self.client = None

    async def _run(self, action: SshShellActionConfig, context: ComponentActionContext) -> Any:
        return await SshShellAction(
            self.owner,
            action,
            self.config.base_dir,
            self.config.env,
            self.client
        ).run(context)

    def _create_client(self) -> SshClient:
        return SshClient(self._build_connection_params(self.config.connection))

    def _build_connection_params(self, config: SshConnectionConfig) -> SshConnectionParams:
        return SshConnectionParams(
            host=config.host,
            port=config.port,
            auth=self._build_auth_params(config.auth),
            keepalive_interval=int(parse_time(config.keepalive_interval)),
        )

    def _build_auth_params(self, config) -> SshAuthParams:
        if config.type == SshAuthType.KEYFILE:
            return SshKeyfileAuthParams(
                username=config.username,
                keyfile=config.keyfile,
                passphrase=config.passphrase,
            )

        if config.type == SshAuthType.PASSWORD:
            return SshPasswordAuthParams(
                username=config.username,
                password=config.password,
            )

        raise ValueError(f"Unsupported SSH auth type: {config.type}")
