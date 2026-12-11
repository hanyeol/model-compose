from __future__ import annotations

from typing import Tuple
import struct

# Wire frame layout (BE):
#   header_length: u32
#   binary_length: u32
#   <header_length bytes of JSON header>
#   <binary_length bytes of opaque binary payload>
#
# `IpcFrame` encapsulates the prefix struct so channels and IpcMessage
# don't have to redeclare it — they interact with frames only through
# the class methods below.
_PREFIX = struct.Struct(">II")

class IpcFrame:
    """Wire-level IPC frame helpers.

    Channels read a fixed-size prefix, derive the body length from it,
    and read the body — they never touch the struct format directly.
    `IpcMessage` uses ``pack_prefix`` / ``unpack_prefix`` for (de)serialization.
    """

    @classmethod
    def prefix_size(cls) -> int:
        return _PREFIX.size

    @classmethod
    def pack_prefix(cls, header_length: int, binary_length: int) -> bytes:
        return _PREFIX.pack(header_length, binary_length)

    @classmethod
    def unpack_prefix(cls, prefix: bytes) -> Tuple[int, int]:
        return _PREFIX.unpack(prefix)

    @classmethod
    def body_length(cls, prefix: bytes) -> int:
        header_length, binary_length = _PREFIX.unpack(prefix)

        return header_length + binary_length
