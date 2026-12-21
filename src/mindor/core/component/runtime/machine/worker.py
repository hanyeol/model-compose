from __future__ import annotations

from mindor.dsl.schema.runtime import RuntimeType
from mindor.core.component.runtime.common import ComponentRuntimeWorker
from mindor.core.component.runtime.base.ipc_message import IpcStartPayload
from mindor.core.component.runtime.base.ipc_stdio_channel import stdio_worker_factory
from mindor.core.component.runtime.virtualenv.label import resolve_venv_label
from mindor.core.foundation.runtime.ipc_dispatcher import IpcStdioDispatcher
from mindor.core.foundation.runtime.ipc_message import IpcMessage
from mindor.core.foundation.runtime.ipc_stdio_channel import IpcStdioChannel, IpcStdioListener
from mindor.core.utils.locks import FileLock
from mindor.core.utils.streams.stdio_pipe import create_stdio_pipe_stream
from pathlib import Path
import asyncio, sys, os, shutil, subprocess, tempfile, venv

class ComponentMachineSubprocessWorker(ComponentRuntimeWorker):
    """Component worker subprocess spawned by the in-machine dispatcher.

    One of these runs for each component sharing the machine; each lives
    in its own Python interpreter and loads its own model. Transport I/O
    is inherited from ``ComponentRuntimeWorker`` — the channel passed
    in is the ``IpcStdioChannel`` the dispatcher's bridging subprocess
    carved off from fd 0/1 before redirecting them to stderr."""

def main() -> None:
    """Machine-side subprocess entrypoint, invoked as
    ``python -m mindor.core.component.runtime.machine.worker`` by the
    in-machine dispatcher. Reads framed IPC from stdin, writes to stdout;
    the dispatcher proxies those frames to/from the host-side WebSocket.

    Reads the START frame first so we can inspect the component config.
    When ``runtime.type == virtualenv`` and we're still in the machine
    system Python (i.e. ``MINDOR_WORKER_IN_VENV`` is unset), provision a
    per-component venv under ``MINDOR_VENV_DIR``, serialize the START
    frame to a tmp file, and ``os.execv`` into the venv's Python running
    this same module. ``MINDOR_START_MESSAGE_FILE`` hands the pre-read
    START to the post-exec process so it can skip the stdin read that
    would otherwise block waiting for a frame the dispatcher already
    delivered.
    """
    channel = IpcStdioChannel(create_stdio_pipe_stream())
    message = _read_start_message(channel)

    # Apply before branching: venv provisioning below reads PATH via
    # ``shutil.which("uv")`` and honors ``UV_*`` during install, so
    # ``runtime.env`` has to land in os.environ before ``_launch_in_venv``.
    # The subsequent ``os.environ.copy()`` in ``_launch_in_venv`` then
    # carries these keys (``LD_LIBRARY_PATH``, ``CUDA_VISIBLE_DEVICES``,
    # etc.) through to the exec'd venv python.
    _apply_runtime_env(message)

    if _should_launch_in_venv(message):
        _launch_in_venv(message, channel)
        return  # unreachable — os.execv replaced the process image

    dispatcher = IpcStdioDispatcher(
        IpcStdioListener(channel),
        stdio_worker_factory(ComponentMachineSubprocessWorker),
        start_message=message,
    )

    try:
        asyncio.run(dispatcher.serve())
    except KeyboardInterrupt:
        # Parent forwards SIGINT to the process group on `model-compose down`
        # / Ctrl+C; the dispatch loop already ran its shutdown in `finally`,
        # so there's nothing left to report.
        pass

def _read_start_message(channel: IpcStdioChannel) -> IpcMessage:
    """Return the START frame from the handoff tmp file when the pre-exec
    worker wrote one; otherwise read it fresh from the dispatcher pipe."""
    start_message_file = os.environ.pop("MINDOR_START_MESSAGE_FILE", None)

    if start_message_file is not None:
        with open(start_message_file, "rb") as f:
            payload = f.read()

        try:
            os.unlink(start_message_file)
        except OSError:
            pass

        return IpcMessage.deserialize(payload)

    frame = channel.recv_sync()

    if frame is None:
        raise RuntimeError("Expected IPC message, got EOF")

    return IpcMessage.deserialize(frame)

def _should_launch_in_venv(message: IpcMessage) -> bool:
    """True when the component asks for venv isolation and we're still in
    the machine's system Python. The post-exec worker finds
    ``MINDOR_WORKER_IN_VENV`` set and short-circuits, so the decision point lives
    only on the first-hop subprocess."""
    if os.environ.get("MINDOR_WORKER_IN_VENV"):
        return False

    try:
        payload = IpcStartPayload.model_validate(message.payload or {})
    except Exception:
        return False

    return payload.component_config.runtime.type == RuntimeType.VIRTUALENV

def _apply_runtime_env(message: IpcMessage) -> None:
    """Merge the component's ``runtime.env`` into os.environ. Skips silently
    when the START payload can't be validated or the runtime type has no
    ``env`` field (``native`` / ``docker`` / ``container``)."""
    try:
        payload = IpcStartPayload.model_validate(message.payload or {})
    except Exception:
        return

    runtime_env = getattr(payload.component_config.runtime, "env", None)

    if runtime_env:
        os.environ.update(runtime_env)

def _launch_in_venv(message: IpcMessage, channel: IpcStdioChannel) -> None:
    """Provision the component's venv, stash the START frame for the
    post-exec worker to pick up, and ``os.execv`` into the venv's Python.
    The venv's python runs the same ``mindor.core.component.runtime.machine.worker``
    module so the only observable change is which interpreter owns the
    process.

    Before exec we have to dup the carved IPC fds back onto fd 0/1 —
    ``create_stdio_pipe_stream`` redirected those to stderr on this
    process so user-code ``print(...)`` can't corrupt the stream. The
    exec'd process runs the same carving again and expects fd 0/1 to
    still be the dispatcher pipe pair, so we restore them first.
    """
    payload = IpcStartPayload.model_validate(message.payload or {})
    venv_label = resolve_venv_label(payload.component_config)

    venv_dir = Path(os.environ["MINDOR_VENV_DIR"])
    mindor_src_dir = Path(os.environ["MINDOR_SRC_DIR"])
    mindor_version = os.environ.get("MINDOR_SRC_VERSION", "")

    venv_python = _provision_venv(
        venv_path=venv_dir / venv_label,
        mindor_src_dir=mindor_src_dir,
        mindor_version=mindor_version,
    )

    start_message_file = _write_start_message(message)

    # Restore the IPC pipes to fd 0/1 so the exec'd process's channel
    # carving finds them in the usual slots. The carved fds
    # (``channel.ipc_in`` / ``channel.ipc_out``) point at the original
    # stdin/stdout before setup redirected 0/1 to stderr.
    os.dup2(channel.ipc_in.fileno(), 0)
    os.dup2(channel.ipc_out.fileno(), 1)

    env = os.environ.copy()
    env["MINDOR_START_MESSAGE_FILE"] = start_message_file
    env["MINDOR_WORKER_IN_VENV"] = "1"
    env["PATH"] = str(venv_python.parent) + os.pathsep + env.get("PATH", "")
    env["VIRTUAL_ENV"] = str(venv_python.parent.parent)

    os.execve(
        str(venv_python),
        [ str(venv_python), "-m", "mindor.core.component.runtime.machine.worker" ],
        env,
    )

def _write_start_message(message: IpcMessage) -> str:
    """Serialize ``message`` to a tmp file so the post-exec worker can
    read it. Lands under ``TMPDIR`` (volume-backed on the ephemeral-
    disk path, wiped on machine stop); the post-exec worker unlinks
    after reading."""
    start_fd, start_message_file = tempfile.mkstemp(prefix="mindor-start-", suffix=".bin")

    try:
        with os.fdopen(start_fd, "wb") as f:
            f.write(message.serialize())
    except BaseException:
        os.unlink(start_message_file)
        raise

    return start_message_file

def _provision_venv(venv_path: Path, mindor_src_dir: Path, mindor_version: str) -> Path:
    """Ensure a venv exists at ``venv_path`` with ``mindor`` and bootstrap
    requirements installed. Returns the venv's Python interpreter path.

    Idempotent across concurrent callers: holding a file lock on
    ``venv_path/.mindor.lock``, one caller creates the venv and installs
    while others wait. Cached by the mindor source version — a matching
    sentinel short-circuits the install path entirely."""
    venv_path = venv_path.resolve()
    venv_path.mkdir(parents=True, exist_ok=True)

    with FileLock(venv_path / ".mindor.lock"):
        venv_python = _venv_python(venv_path)
        version_path = venv_path / ".mindor-src-version"
        installed_version = version_path.read_text().strip() if version_path.exists() else None

        if installed_version == mindor_version and venv_python.exists():
            return venv_python

        if not venv_python.exists():
            builder = venv.EnvBuilder(with_pip=True, clear=False, upgrade_deps=False)
            builder.create(str(venv_path))

        _install_mindor(venv_path, mindor_src_dir)
        _install_bootstrap_requirements(venv_path, mindor_src_dir)

        version_path.write_text(mindor_version)

    return venv_python

def _install_mindor(venv_path: Path, mindor_src_dir: Path) -> None:
    """Point the venv at the machine-resident mindor source via a
    ``.pth`` file. Mirrors the host-side editable-install pattern: a
    single ``.pth`` entry is enough for ``import mindor`` to resolve
    inside the venv without paying a pip install cost for the source
    itself."""
    site_packages = _venv_site_packages(venv_path)
    site_packages.mkdir(parents=True, exist_ok=True)

    (site_packages / "mindor.pth").write_text(f"{mindor_src_dir}\n")

    # Belt and suspenders: if a prior run copied mindor into
    # site-packages, remove it so the .pth is the only source of truth
    # going forward.
    stale_mindor_dir = site_packages / "mindor"

    if stale_mindor_dir.is_dir() and not stale_mindor_dir.is_symlink():
        shutil.rmtree(stale_mindor_dir)

def _install_bootstrap_requirements(venv_path: Path, mindor_src_dir: Path) -> None:
    """Install mindor's own runtime requirements (pydantic, aiohttp, ulid,
    etc.) into the venv. Component-specific requirements install lazily
    once the worker runs under this venv — ``install_packages`` there
    targets ``sys.executable`` which is now the venv's python."""
    requirements_path = mindor_src_dir / "mindor" / "core" / "runtime" / "bootstrap" / "requirements.txt"

    if not requirements_path.exists():
        return

    uv_path = shutil.which("uv")

    if uv_path:
        # uv hardlinks wheels from its cache across venvs on the same disk;
        # on filesystems without hardlinks (MooseFS) the caller sets
        # UV_LINK_MODE=copy in the machine env.
        command = [uv_path, "pip", "install", "--python", str(_venv_python(venv_path))]
    else:
        command = [str(_venv_pip(venv_path)), "install", "--disable-pip-version-check"]

    # websockets is used by the worker subprocess for IPC — same as the
    # machine's base install.
    subprocess.run(command + ["websockets", "-r", str(requirements_path)], check=True)

def _venv_python(venv_path: Path) -> Path:
    if sys.platform == "win32":
        return venv_path / "Scripts" / "python.exe"

    return venv_path / "bin" / "python"

def _venv_pip(venv_path: Path) -> Path:
    if sys.platform == "win32":
        return venv_path / "Scripts" / "pip.exe"

    return venv_path / "bin" / "pip"

def _venv_site_packages(venv_path: Path) -> Path:
    """Locate the venv's site-packages. Python's layout varies between
    POSIX (``lib/pythonX.Y/site-packages``) and Windows (``Lib/site-packages``);
    probe both so we don't guess wrong on an unexpected base image."""
    for candidate in [
        venv_path / "lib",
        venv_path / "Lib",
    ]:
        if not candidate.exists():
            continue

        for child in candidate.iterdir():
            site_packages = child / "site-packages" if child.is_dir() else None

            if site_packages is not None and site_packages.exists():
                return site_packages

        site_packages = candidate / "site-packages"

        if site_packages.exists():
            return site_packages

    raise RuntimeError(f"site-packages not found under {venv_path}")

if __name__ == "__main__":
    main()
