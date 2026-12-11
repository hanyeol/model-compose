from __future__ import annotations
from typing import Optional, Dict, Any
from enum import Enum
from dataclasses import dataclass, field
from .ipc_frame import IpcFrame
import json, time

# Wire frame layout (see ``IpcFrame``):
#   prefix (header_len:u32 BE, binary_len:u32 BE) + header + binary
#
# The binary trailer travels out-of-band from the JSON header — used for
# STREAM_CHUNK BYTES payloads to avoid base64 overhead, but not tied to any
# particular message type. Channels only need the prefix to know the total
# frame size; they do not interpret the JSON header.

class IpcMessageType(str, Enum):
    """IPC message types for process communication"""
    START        = "start"
    STOP         = "stop"
    RUN          = "run"
    CANCEL       = "cancel"
    RESULT       = "result"
    ERROR        = "error"
    HEARTBEAT    = "heartbeat"
    STATUS       = "status"
    EVENT        = "event"
    # Reverse-direction component calls.
    CALL         = "call"
    CALL_RESULT  = "call-result"
    CALL_ERROR   = "call-error"
    CALL_CANCEL  = "call-cancel"
    # Stream multiplexing
    STREAM_PULL  = "stream-pull"
    STREAM_CHUNK = "stream-chunk"
    STREAM_END   = "stream-end"
    STREAM_ABORT = "stream-abort"
    STREAM_CLOSE = "stream-close"

@dataclass
class IpcMessage:
    """Message format for inter-process communication.

    `binary` is an optional opaque bytes trailer transmitted alongside the
    JSON header but not embedded in it. Any message type may carry a binary
    trailer; currently STREAM_CHUNK uses it for BYTES-kind stream payloads.
    """
    type: IpcMessageType
    request_id: Optional[str] = None
    payload: Optional[Dict[str, Any]] = None
    timestamp: int = field(default_factory=lambda: int(time.time() * 1000))
    binary: Optional[bytes] = None

    def to_dict(self) -> Dict[str, Any]:
        """Serialize the JSON header to a dictionary. Excludes the binary trailer."""
        return {
            "type": self.type.value,
            "request_id": self.request_id,
            "payload": self.payload,
            "timestamp": self.timestamp,
        }

    def serialize(self) -> bytes:
        """Serialize to a complete wire frame: prefix + JSON header + binary trailer."""
        header = json.dumps(self.to_dict(), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        binary = self.binary or b""

        return IpcFrame.pack_prefix(len(header), len(binary)) + header + binary

    @classmethod
    def deserialize(cls, data: bytes) -> IpcMessage:
        """Reconstruct an IpcMessage from a complete wire frame."""
        prefix_size = IpcFrame.prefix_size()

        if len(data) < prefix_size:
            raise ValueError(f"IPC frame too short: {len(data)} bytes")

        header_length, binary_length = IpcFrame.unpack_prefix(data[:prefix_size])
        expected_length = prefix_size + header_length + binary_length

        if len(data) != expected_length:
            raise ValueError(f"IPC frame length mismatch: expected {expected_length} bytes, got {len(data)}")

        header_end = prefix_size + header_length
        header_dict = json.loads(data[prefix_size:header_end].decode("utf-8"))
        binary = bytes(data[header_end:header_end + binary_length]) if binary_length else None

        return cls(
            type=IpcMessageType(header_dict["type"]),
            request_id=header_dict.get("request_id"),
            payload=header_dict.get("payload"),
            timestamp=header_dict.get("timestamp", int(time.time() * 1000)),
            binary=binary,
        )
