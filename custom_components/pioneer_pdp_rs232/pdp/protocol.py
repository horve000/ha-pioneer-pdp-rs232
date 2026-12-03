"""Frame builders and reply parser for Pioneer PDP displays on RS-232.

Every frame is ``STX + "**" + command [+ parameter] + ETX``. The display
answers with a framed echo or status value (for example ``INPS01``), or with
``XXX`` when the command cannot be processed in its current state and ``ERR``
for an unknown command.
"""

from __future__ import annotations

from typing import Any

from .const import (
    AV_BY_CODE,
    INPUT_BY_CODE,
    MULTI_WINDOW_BY_CODE,
    MULTI_WINDOW_SWAP,
    SCREEN_SIZE_BY_CODE,
    AvSelection,
    InputSource,
    MultiWindow,
    ScreenSize,
)

STX = 0x02
ETX = 0x03
ID = "**"


def frame(command: str) -> bytes:
    """Wrap a command in the RS-232 frame."""
    return bytes([STX]) + f"{ID}{command}".encode("ascii") + bytes([ETX])


# --- Command builders -------------------------------------------------------


def power(on: bool) -> str:
    """Build a power on/standby command."""
    return "PON" if on else "POF"


def volume_set(raw: int) -> str:
    """Build an absolute volume command (000-060)."""
    return f"VOL{max(0, min(60, raw)):03d}"


VOLUME_MAX = "VOLUPF"
VOLUME_MIN = "VOLDWF"


def volume_step(up: bool, steps: int = 1) -> str:
    """Build a relative volume step command (1-9)."""
    return f"{'VOLUP' if up else 'VOLDW'}{max(1, min(9, steps))}"


def mute(on: bool) -> str:
    """Build an audio-mute command (S00 = mute off, S01 = mute on)."""
    return "AMTS01" if on else "AMTS00"


def select_input(source: InputSource) -> str:
    """Build an input-select command."""
    return f"INPS{source.value:02d}"


def av_selection(value: AvSelection) -> str:
    """Build an AV-selection (picture preset) command."""
    return f"AVSS{value.value:02d}"


def screen_size(value: ScreenSize) -> str:
    """Build a screen-size (aspect) command."""
    return f"SZMS{value.value:02d}"


def osd(on: bool) -> str:
    """Build an on-screen-display on/off command."""
    return "OSDS01" if on else "OSDS00"


def multi_window(value: MultiWindow) -> str:
    """Build a PiP / multi-window mode command."""
    return f"MSTS{value.value:02d}"


def multi_window_swap() -> str:
    """Build the PiP command that swaps the main and sub picture."""
    return f"MSTS{MULTI_WINDOW_SWAP:02d}"


def remote_key(code: int) -> str:
    """Build a remote-control key command (``RMC Sxx``)."""
    return f"RMCS{code:02d}"


# Read-only status queries. Sending the command without a parameter returns
# the current value.
QUERIES: dict[str, str] = {
    "volume": "VOL",
    "mute": "AMT",
    "source": "INP",
    "av_selection": "AVS",
    "screen_size": "SZM",
    "multi_window": "MST",
}


# --- Reply parser -----------------------------------------------------------


def parse_reply(text: str) -> tuple[str, Any] | None:
    """Decode one reply frame into a ``(field, value)`` state update.

    Returns ``None`` when the frame carries nothing we track. A few bytes of
    leading line noise are tolerated, as the panel can emit junk on power-up.
    """
    cleaned = _clean(text)
    if not cleaned:
        return None
    for start in range(min(len(cleaned), 4)):
        if (result := _parse_token(cleaned[start:])) is not None:
            return result
    return None


def _clean(text: str) -> str:
    """Upper-case and drop non-printable bytes."""
    return "".join(c for c in text.strip().upper() if 0x20 <= ord(c) <= 0x7E)


def _parse_token(token: str) -> tuple[str, Any] | None:
    if not token:
        return None

    # Generic acknowledgements.
    if token == "OK":
        return ("ack", True)
    if token == "XXX":
        return ("rejected", token)
    if token == "ERR":
        return ("error", token)

    # Power is only ever reported as the echo of the command we sent.
    if token == "PON":
        return ("power", True)
    if token == "POF":
        return ("power", False)

    if token.startswith("VOL") and token[3:].isdigit():
        return ("volume_raw", int(token[3:]))

    if token.startswith("AMTS") and len(token) == 6:
        # S00 = mute OFF, S01 = mute ON.
        return ("mute", token[4:] == "01")

    if token.startswith("INPS") and token[4:].isdigit():
        return ("source", INPUT_BY_CODE.get(int(token[4:])))

    if token.startswith("AVSS") and token[4:].isdigit():
        return ("av_selection", AV_BY_CODE.get(int(token[4:])))

    if token.startswith("SZMS") and token[4:].isdigit():
        return ("screen_size", SCREEN_SIZE_BY_CODE.get(int(token[4:])))

    if token.startswith("MSTS") and token[4:].isdigit():
        mode = MULTI_WINDOW_BY_CODE.get(int(token[4:]))
        # S08 is the swap action and carries no state.
        return ("multi_window", mode) if mode is not None else None

    return None
