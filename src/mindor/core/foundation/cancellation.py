from typing import Optional
import asyncio, threading

_POLL_INTERVAL = 0.1

class CancellationToken:
    def __init__(self):
        self._event: threading.Event = threading.Event()
        self._reason: Optional[str] = None

    def cancel(self, reason: Optional[str] = None) -> None:
        self._reason = reason
        self._event.set()

    def is_cancelled(self) -> bool:
        return self._event.is_set()

    def wait(self, timeout: Optional[float] = None) -> bool:
        return self._event.wait(timeout)

    @property
    def reason(self) -> Optional[str]:
        return self._reason

async def wait_until_cancelled(token: CancellationToken) -> None:
    """Await until ``token`` is cancelled.

    Polls the underlying ``threading.Event`` on a worker thread with a short
    timeout so cancelling the enclosing asyncio task reliably releases the
    worker. Without this, a bare ``asyncio.to_thread(token.wait)`` leaves the
    worker thread blocked in ``Event.wait()`` forever on the normal-shutdown
    path, which keeps the default executor from shutting down and hangs
    ``asyncio.run()`` cleanup.
    """
    stop_polling = threading.Event()

    def _poll() -> None:
        while not stop_polling.is_set():
            if token.wait(timeout=_POLL_INTERVAL):
                return

    try:
        await asyncio.to_thread(_poll)
    finally:
        stop_polling.set()
