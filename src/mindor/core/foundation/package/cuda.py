from typing import Optional, Tuple
import functools, platform, re, shutil, subprocess, sys

@functools.lru_cache(maxsize=1)
def get_cuda_driver_version() -> Optional[Tuple[int, int]]:
    """Detect the host NVIDIA driver's CUDA runtime version via `nvidia-smi`.

    Returns (major, minor) on Linux x86_64/aarch64 and Windows AMD64 when a
    working driver is present, None otherwise (unsupported platform, no
    nvidia-smi, or probe failure). Callers that gate Linux-only wheels
    (flash-attn, natten, flashinfer) must add their own platform check.
    """
    if _is_cuda_installable_system():
        return _probe_cuda_driver_version()

    return None

def is_cuda_installed() -> bool:
    """True when `nvidia-smi` is on PATH (proxy for a usable NVIDIA driver).

    Cross-platform: returns True on Linux x86_64/aarch64 and Windows AMD64
    when `nvidia-smi` is present. Callers that gate Linux-only wheels must
    add their own platform check.
    """
    if _is_cuda_installable_system():
        return shutil.which("nvidia-smi") is not None

    return False

def _probe_cuda_driver_version() -> Optional[Tuple[int, int]]:
    nvidia_smi = shutil.which("nvidia-smi")

    if nvidia_smi is None:
        return None

    try:
        result = subprocess.run(
            [ nvidia_smi ],
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (subprocess.SubprocessError, OSError):
        return None

    if result.returncode != 0:
        return None

    match = re.search(r"CUDA Version:\s*(\d+)\.(\d+)", result.stdout)

    if match is None:
        return None

    return int(match.group(1)), int(match.group(2))

def _is_cuda_installable_system() -> bool:
    if sys.platform == "linux":
        return platform.machine() in ("x86_64", "aarch64")

    if sys.platform == "win32":
        return platform.machine() == "AMD64"

    return False
