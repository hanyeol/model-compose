from __future__ import annotations

from mindor.core.foundation.runtime.ipc_dispatcher import IpcDispatcher
from mindor.core.foundation.runtime.ipc_websocket_channel import IpcWebSocketListener
from mindor.core.foundation.variable.time import parse_time
import argparse, asyncio, os, sys

def main() -> None:
    """In-machine dispatcher entrypoint, invoked as
    ``python -m mindor.core.machine.dispatcher`` from the pod bootstrap.
    Accepts N authorized WebSocket connections and spawns one subprocess
    per connection running ``--worker-module``. The worker module itself
    lives in the caller's layer — this module only knows how to listen,
    authorize, and dispatch, which keeps the machine runtime agnostic of
    what the pod ends up running."""
    parser = argparse.ArgumentParser(prog="mindor-machine-dispatcher")
    parser.add_argument("--port", type=int, default=int(os.environ.get("MINDOR_WORKER_PORT", "8000")))
    parser.add_argument("--host", type=str, default="0.0.0.0")
    parser.add_argument("--worker-module", required=True)
    args = parser.parse_args()

    auth_token = os.environ.get("MINDOR_WORKER_AUTH_TOKEN")

    if not auth_token:
        # Without the shared secret the websocket endpoint is open to the
        # internet via the pod proxy URL. Refuse to serve.
        print("machine-dispatcher: MINDOR_WORKER_AUTH_TOKEN env is required", file=sys.stderr)
        sys.exit(2)

    ping_interval = os.environ.get("MINDOR_WORKER_PING_INTERVAL")
    ping_timeout  = os.environ.get("MINDOR_WORKER_PING_TIMEOUT")

    listener = IpcWebSocketListener(
        auth_token=auth_token,
        host=args.host,
        port=args.port,
        **({ "ping_interval": parse_time(ping_interval) or None } if ping_interval else {}),
        **({ "ping_timeout":  parse_time(ping_timeout)  or None } if ping_timeout  else {}),
    )

    dispatcher = IpcDispatcher(listener, args.worker_module)

    asyncio.run(dispatcher.serve())

if __name__ == "__main__":
    main()
