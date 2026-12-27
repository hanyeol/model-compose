from __future__ import annotations

from typing import Optional, Dict
from mindor.core.utils.compat.asyncio import async_timeout
import asyncio, re, ulid

# Q.850 causes reported when a call ends unanswered; any other cause is "failed".
_DIAL_STATUSES: Dict[int, str] = {
    1:  "unavailable",  # unallocated number
    3:  "unavailable",  # no route to destination
    17: "busy",
    18: "no-answer",    # no response from the phone
    19: "no-answer",    # rang out
    20: "unavailable",  # subscriber absent
    21: "declined",
    27: "unavailable",  # destination out of order
    28: "unavailable",  # invalid number format
}

_CONNECT_TIMEOUT = 5.0
_RESPONSE_TIMEOUT = 5.0

# How long the Hangup event that explains a failed call may trail the failure itself.
_CAUSE_TIMEOUT = 1.0

# Margin on top of the dial timeout to cover a lost OriginateResponse.
_ORIGINATE_MARGIN = 10.0

# A dial string is `Tech/resource`. '&' would ring several parties at once, and
# line breaks would inject extra manager commands, so only plain characters pass.
_ENDPOINT_PATTERN = re.compile(r"[A-Za-z0-9]+/[A-Za-z0-9_.+*#@:;=/-]+")
_CALLER_ID_PATTERN = re.compile(r"\+?[0-9A-Za-z*#]+")

class AsteriskManagerError(RuntimeError):
    pass

class AsteriskManager:
    """One session with the Asterisk Manager Interface, opened per call placed."""
    def __init__(
        self,
        host: str,
        port: int,
        username: str,
        password: str,
    ):
        self.host: str = host
        self.port: int = port
        self.username: str = username
        self.password: str = password

        self._reader: Optional[asyncio.StreamReader] = None
        self._writer: Optional[asyncio.StreamWriter] = None

    async def __aenter__(self) -> AsteriskManager:
        try:
            self._reader, self._writer = await asyncio.wait_for(
                asyncio.open_connection(self.host, self.port), _CONNECT_TIMEOUT
            )
        except (OSError, asyncio.TimeoutError) as e:
            raise AsteriskManagerError(f"Cannot reach the Asterisk Manager Interface at {self.host}:{self.port}") from e

        try:
            await asyncio.wait_for(self._reader.readline(), _CONNECT_TIMEOUT)  # banner
            response = await self._request("Login", Username=self.username, Secret=self.password)

            if response.get("Response") != "Success":
                raise AsteriskManagerError(f"Asterisk Manager login failed: {response.get('Message')}")
        except BaseException:
            self._writer.close()
            raise

        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        self._writer.close()

    async def dial(
        self,
        endpoint: str,
        context: str,
        dial_id: str,
        timeout: float,
        caller_id: Optional[str] = None,
    ) -> str:
        """Ring `endpoint` and, once answered, run it through `context`.

        Returns "answered", "no-answer", "busy", "declined", "unavailable" or "failed".
        Cancelling stops the ringing.
        """
        if not _ENDPOINT_PATTERN.fullmatch(endpoint):
            raise ValueError(f"Invalid Asterisk endpoint: {endpoint!r}")

        if caller_id is not None and not _CALLER_ID_PATTERN.fullmatch(caller_id):
            raise ValueError(f"Invalid caller ID: {caller_id!r}")

        channel_id = f"mc-{dial_id}"

        try:
            response = await self._request(
                "Originate",
                Channel=endpoint,
                ChannelId=channel_id,
                Context=context,
                Exten="s",
                Priority="1",
                Timeout=str(int(timeout * 1000)),
                CallerID=f"<{caller_id}>" if caller_id else None,
                Variable=f"MINDOR_DIAL_ID={dial_id}",
                Async="true",
            )

            if response.get("Response") != "Success":
                raise AsteriskManagerError(f"Asterisk refused to place the call: {response.get('Message')}")

            # Asterisk enforces the ring timeout itself; the margin only covers a lost event.
            async with async_timeout(timeout + _ORIGINATE_MARGIN):
                while True:
                    event = await self._read_message()

                    if event.get("Event") == "OriginateResponse" and event.get("ActionID") == response["ActionID"]:
                        break
        except BaseException:
            await self._write("Hangup", Channel=channel_id)
            raise

        if event.get("Response") == "Success":
            return "answered"

        # OriginateResponse reports most failures alike; the cause is in the channel's Hangup event.
        # A phone that is unknown or not registered never gets a channel, so none follows.
        try:
            async with async_timeout(_CAUSE_TIMEOUT):
                while event.get("Event") != "Hangup" or event.get("Uniqueid") != channel_id:
                    event = await self._read_message()
        except asyncio.TimeoutError:
            return "unavailable"

        return _DIAL_STATUSES.get(int(event.get("Cause", 0)), "failed")

    async def _request(self, action: str, **headers: Optional[str]) -> Dict[str, str]:
        action_id = await self._write(action, **headers)

        async with async_timeout(_RESPONSE_TIMEOUT):
            while True:
                message = await self._read_message()

                if "Response" in message and "Event" not in message and message.get("ActionID") == action_id:
                    return message

    async def _write(self, action: str, **headers: Optional[str]) -> str:
        action_id = str(ulid.ulid())
        lines = [ f"Action: {action}", f"ActionID: {action_id}" ]
        lines.extend(f"{name}: {value}" for name, value in headers.items() if value is not None)

        if any("\r" in line or "\n" in line for line in lines):
            raise ValueError("Asterisk Manager headers cannot contain line breaks")

        self._writer.write(("\r\n".join(lines) + "\r\n\r\n").encode())
        await self._writer.drain()

        return action_id

    async def _read_message(self) -> Dict[str, str]:
        message: Dict[str, str] = {}

        while True:
            line = await self._reader.readline()

            if not line:
                raise AsteriskManagerError("Asterisk closed the manager connection")

            text = line.decode("utf-8", errors="replace").rstrip("\r\n")

            if not text:
                if message:
                    return message
                continue

            name, _, value = text.partition(":")
            message[name] = value.strip()
