from typing import Type
from mindor.core.foundation.runtime.ipc_message import IpcMessage
from mindor.core.foundation.runtime.ipc_stdio_channel import IpcStdioChannel, IpcStdioWorkerFactory
from mindor.core.component.runtime.common import ComponentRuntimeWorker
from mindor.core.component.runtime.base.ipc_message import IpcStartPayload

def stdio_worker_factory(worker_class: Type[ComponentRuntimeWorker]) -> IpcStdioWorkerFactory:
    """Build an ``IpcStdioChannel`` factory that constructs ``worker_class``
    from a START payload, handing it the channel for transport I/O."""
    def _factory(message: IpcMessage, channel: IpcStdioChannel) -> ComponentRuntimeWorker:
        payload = IpcStartPayload.model_validate(message.payload or {})

        return worker_class(
            payload.component_id,
            payload.component_config,
            payload.global_configs,
            channel,
        )

    return _factory
