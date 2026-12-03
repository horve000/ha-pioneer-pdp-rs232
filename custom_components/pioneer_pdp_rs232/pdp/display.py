"""Asynchronous Pioneer PDP display driver over RS-232.

``PioneerDisplay`` owns the serial connection, decodes the framed reply stream
into a shared :class:`DisplayState` and notifies subscribers on every change
(``local_push``). The port is opened through ``serialx``, so a local serial
device and an ESPHome serial proxy (such as the AUX-2's RS-232 port) both work
by URL.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from serialx import open_serial_connection

from . import protocol
from .const import (
    DEFAULT_BAUD,
    VOLUME_RAW_MAX,
    VOLUME_RAW_MIN,
    AvSelection,
    InputSource,
    MultiWindow,
    ScreenSize,
)

_LOGGER = logging.getLogger(__name__)

_STX = 0x02
_ETX = 0x03

# Minimum gap between frames; the display drops bytes if pushed too fast.
_COMMAND_GAP = 0.08
# Flush a partially buffered frame after this long without new bytes.
_PARTIAL_FRAME_TIMEOUT = 0.4

# Liveness polling. The panel answers status frames only while it is awake, so
# a reply proves it is on and silence proves standby. Poll faster while on so a
# remote-side power-off is noticed quickly, slower while off.
_POLL_INTERVAL_ON = 15
_POLL_INTERVAL_OFF = 120
_POLL_TIMEOUT = 1.2

StateCallback = Callable[["DisplayState | None"], None]


@dataclass
class DisplayState:
    """Snapshot of everything we decode from the display."""

    power: bool | None = None
    volume_raw: int | None = None
    mute: bool | None = None
    source: InputSource | None = None
    av_selection: AvSelection | None = None
    screen_size: ScreenSize | None = None
    multi_window: MultiWindow | None = None
    last_command: str | None = None
    last_response: str | None = None
    last_error: str | None = None


@dataclass(frozen=True)
class DisplayModel:
    """Capabilities of a particular Pioneer display."""

    key: str
    name: str


PDP_4280XD = DisplayModel(key="pdp_4280xd", name="PDP-4280XD")
MODELS: dict[str, DisplayModel] = {PDP_4280XD.key: PDP_4280XD}


class PioneerDisplay:
    """Async driver for a Pioneer PDP display on a serial port."""

    def __init__(
        self,
        port: str,
        model: DisplayModel = PDP_4280XD,
        baud: int = DEFAULT_BAUD,
    ) -> None:
        """Initialise the driver. Call :meth:`connect` to open the port."""
        self.port = port
        self.model = model
        self.baud = baud
        self.state = DisplayState()

        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None
        self._read_task: asyncio.Task[None] | None = None
        self._refresh_task: asyncio.Task[None] | None = None
        self._poll_task: asyncio.Task[None] | None = None
        self._write_lock = asyncio.Lock()
        self._subscribers: list[StateCallback] = []
        self._raw_listeners: list[Callable[[str], None]] = []
        self._connected = False

    # --- Connection lifecycle ----------------------------------------------

    @property
    def connected(self) -> bool:
        """True while the serial port is open and the reader is running."""
        return self._connected

    async def connect(self) -> None:
        """Open the serial port and start reading replies.

        ``port`` may be a local device (``/dev/ttyUSB0``) or any URL serialx
        understands, including an ESPHome serial proxy. 8N1 is the default.
        """
        self._reader, self._writer = await open_serial_connection(
            url=self.port,
            baudrate=self.baud,
        )
        self._connected = True
        # Send nothing on connect: any frame can wake the panel from standby.
        self._read_task = asyncio.create_task(self._read_loop())
        self._poll_task = asyncio.create_task(self._poll_loop())

    async def disconnect(self) -> None:
        """Stop reading and close the serial port."""
        self._connected = False
        if self._refresh_task is not None:
            self._refresh_task.cancel()
            self._refresh_task = None
        if self._poll_task is not None:
            self._poll_task.cancel()
            try:
                await self._poll_task
            except asyncio.CancelledError:
                pass
            self._poll_task = None
        if self._read_task is not None:
            self._read_task.cancel()
            try:
                await self._read_task
            except asyncio.CancelledError:
                pass
            self._read_task = None
        if self._writer is not None:
            self._writer.close()
            self._writer = None
        self._reader = None
        self._notify(None)

    # --- Subscriptions ------------------------------------------------------

    def subscribe(self, callback: StateCallback) -> Callable[[], None]:
        """Register a state-change callback. Returns an unsubscribe function."""
        self._subscribers.append(callback)

        def _unsubscribe() -> None:
            if callback in self._subscribers:
                self._subscribers.remove(callback)

        return _unsubscribe

    def set_optimistic_power(self, on: bool) -> None:
        """Update power locally and notify subscribers.

        The protocol has no power-status query, so write-only transitions are
        reflected here instead of being read back.
        """
        self.state.power = on
        self._notify(self.state)

    # --- Low-level send -----------------------------------------------------

    async def send(self, command: str) -> None:
        """Send one raw command (framing is added here)."""
        if self._writer is None:
            raise ConnectionError("Not connected")
        async with self._write_lock:
            self.state.last_command = command
            self._writer.write(protocol.frame(command))
            await self._writer.drain()
            await asyncio.sleep(_COMMAND_GAP)

    async def send_and_collect(
        self, command: str, timeout: float = 1.0
    ) -> list[str]:
        """Send a raw command and return reply frames seen within ``timeout``."""
        frames: list[str] = []

        def collector(text: str) -> None:
            frames.append(text)

        self._raw_listeners.append(collector)
        try:
            await self.send(command)
            await asyncio.sleep(timeout)
        finally:
            self._raw_listeners.remove(collector)
        return frames

    # --- Read loop ----------------------------------------------------------

    async def _read_loop(self) -> None:
        assert self._reader is not None
        buffer = b""
        try:
            while True:
                # While a partial frame is buffered, time out so it can be
                # flushed; idle with nothing buffered blocks indefinitely.
                timeout = _PARTIAL_FRAME_TIMEOUT if buffer else None
                try:
                    data = await asyncio.wait_for(self._reader.read(256), timeout)
                except TimeoutError:
                    if buffer.strip():
                        self._handle_frame(buffer)
                    buffer = b""
                    continue
                if not data:
                    break  # EOF / port closed
                buffer += data
                while _ETX in buffer:
                    frame_bytes, buffer = buffer.split(bytes([_ETX]), 1)
                    self._handle_frame(frame_bytes)
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001 - any serial error means the link is gone
            _LOGGER.exception("Pioneer PDP read loop failed")
        finally:
            if self._connected:
                # Unexpected drop (not a clean disconnect()).
                self._connected = False
                self._notify(None)

    def _handle_frame(self, frame_bytes: bytes) -> None:
        # Drop the STX and anything before the last one (line noise).
        payload = frame_bytes.split(bytes([_STX]))[-1]
        text = payload.decode("ascii", "replace").strip()
        if not text:
            return

        _LOGGER.debug("RX %r", text)
        self.state.last_response = text
        for listener in list(self._raw_listeners):
            listener(text)

        update = protocol.parse_reply(text)
        if update is None:
            _LOGGER.debug("Unparsed reply: %r", text)
            self._notify(self.state)
            return

        field_name, value = update
        if field_name in ("rejected", "error"):
            self.state.last_error = value
        elif field_name != "ack":
            if field_name == "power" and value is True and self.state.power is not True:
                # The panel just woke up, so a full status read is safe now.
                self.request_refresh()
            setattr(self.state, field_name, value)
        self._notify(self.state)

    # --- Liveness polling ---------------------------------------------------

    async def _poll_loop(self) -> None:
        """Poll for liveness so remote-side power changes are noticed.

        The protocol has no power-status query, but the panel only answers
        status frames while it is awake. A reply therefore means ON, and two
        silent polls in a row mean the panel went to standby.
        """
        misses = 0
        while True:
            interval = (
                _POLL_INTERVAL_ON if self.state.power is True else _POLL_INTERVAL_OFF
            )
            await asyncio.sleep(interval)
            if not self._connected:
                return
            try:
                replies = await self.send_and_collect("INP", _POLL_TIMEOUT)
            except (ConnectionError, OSError):
                return
            except Exception:  # noqa: BLE001 - a failed poll must not kill the loop
                _LOGGER.exception("Liveness poll failed")
                continue

            if replies:
                misses = 0
                if self.state.power is not True:
                    _LOGGER.debug("Display answered, marking it on")
                    self.state.power = True
                    self._notify(self.state)
                    self.request_refresh()
                elif (
                    self.state.av_selection is None
                    or self.state.screen_size is None
                    or self.state.volume_raw is None
                    or self.state.mute is None
                ):
                    # Awake but the state was never filled in (e.g. right after
                    # a restart with the panel already on): read it once.
                    self.request_refresh()
                else:
                    # Keep the PiP state honest: it can be changed from the
                    # remote, and an input change cancels it on the panel.
                    await self.send_and_collect("MST", 0.8)
            else:
                misses += 1
                if self.state.power is True and misses >= 2:
                    _LOGGER.debug("Display silent, marking it off")
                    self.state.power = False
                    self._notify(self.state)

    # --- State refresh ------------------------------------------------------

    async def query_state(self) -> None:
        """Ask the display for its current status."""
        for command in protocol.QUERIES.values():
            await self.send(command)

    def request_refresh(self) -> None:
        """Query the full state once, unless a refresh is already in flight."""
        if not self._connected:
            return
        if self._refresh_task is not None and not self._refresh_task.done():
            return
        self._refresh_task = asyncio.create_task(self._safe_query_state())

    async def _safe_query_state(self) -> None:
        try:
            await self.query_state()
        except Exception:  # noqa: BLE001 - never let a refresh crash the loop
            _LOGGER.exception("State refresh failed")

    def _notify(self, state: "DisplayState | None") -> None:
        for callback in list(self._subscribers):
            try:
                callback(state)
            except Exception:  # noqa: BLE001 - a bad subscriber must not kill us
                _LOGGER.exception("Error in state subscriber")

    # --- Power --------------------------------------------------------------

    async def power_on(self) -> None:
        """Turn the display on, robust against standby.

        In standby the display's controller is asleep: the first frame only
        wakes it (and is often dropped), and it does not report power on its
        own. Send ``PON`` twice, assume it worked, then read the real state.
        """
        await self.send(protocol.power(True))
        await asyncio.sleep(0.5)
        await self.send(protocol.power(True))
        await asyncio.sleep(1.0)
        self.set_optimistic_power(True)
        self.request_refresh()

    async def power_off(self) -> None:
        """Put the display into standby."""
        await self.send(protocol.power(False))
        self.set_optimistic_power(False)

    # --- Volume / mute ------------------------------------------------------

    async def set_volume(self, raw: int) -> None:
        """Set the volume from a raw 000-060 value."""
        clamped = max(VOLUME_RAW_MIN, min(VOLUME_RAW_MAX, raw))
        await self.send(protocol.volume_set(clamped))

    async def volume_up(self, steps: int = 1) -> None:
        """Turn the volume up by ``steps`` (1-9)."""
        await self.send(protocol.volume_step(True, steps))

    async def volume_down(self, steps: int = 1) -> None:
        """Turn the volume down by ``steps`` (1-9)."""
        await self.send(protocol.volume_step(False, steps))

    async def set_mute(self, mute: bool) -> None:
        """Mute or unmute."""
        await self.send(protocol.mute(mute))

    # --- Input / picture ----------------------------------------------------

    async def select_input(self, source: InputSource) -> None:
        """Select an input source."""
        await self.send(protocol.select_input(source))

    async def select_av_selection(self, value: AvSelection) -> None:
        """Select an AV selection (picture preset)."""
        await self.send(protocol.av_selection(value))

    async def select_screen_size(self, value: ScreenSize) -> None:
        """Select a screen size (aspect)."""
        await self.send(protocol.screen_size(value))

    async def select_multi_window(self, value: MultiWindow) -> None:
        """Select a PiP / multi-window mode."""
        await self.send(protocol.multi_window(value))

    async def swap_multi_window(self) -> None:
        """Swap the main and sub picture."""
        await self.send(protocol.multi_window_swap())

    async def set_osd(self, on: bool) -> None:
        """Turn the on-screen display on or off."""
        await self.send(protocol.osd(on))

    async def send_remote_key(self, code: int) -> None:
        """Send a remote-control key code."""
        await self.send(protocol.remote_key(code))

    async def send_raw(self, command: str) -> None:
        """Send a raw command without waiting for a reply."""
        await self.send(command)

    async def collect_raw(self, command: str, timeout: float = 1.0) -> list[str]:
        """Send a raw command and return its replies (convenience alias)."""
        return await self.send_and_collect(command, timeout)


__all__ = [
    "MODELS",
    "PDP_4280XD",
    "DisplayModel",
    "DisplayState",
    "PioneerDisplay",
]
