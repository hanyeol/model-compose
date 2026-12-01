from typing import Optional, Callable
import ctypes, ctypes.util, functools

@functools.lru_cache(maxsize=1)
def _load_libc() -> Optional[ctypes.CDLL]:
    libc_path = ctypes.util.find_library("c")

    if libc_path is None:
        return None

    try:
        return ctypes.CDLL(libc_path)
    except OSError:
        return None

@functools.lru_cache(maxsize=1)
def _get_malloc_trim() -> Optional[Callable[[int], int]]:
    # Only glibc exposes `malloc_trim`; macOS/musl/Windows fall out at `getattr`.
    libc = _load_libc()

    if libc is None:
        return None

    fn = getattr(libc, "malloc_trim", None)

    if fn is None:
        return None

    fn.argtypes = [ctypes.c_size_t]
    fn.restype = ctypes.c_int

    return fn

def malloc_trim() -> None:
    # Return free chunks above the arena trim threshold to the OS. glibc
    # otherwise keeps them for reuse, so large transient allocations (model
    # weights, CPU <-> GPU oscillation) stay resident across arenas.
    fn = _get_malloc_trim()

    if fn is not None:
        fn(0)
