"""Constants for Pioneer PDP plasma displays (2007 generation) on RS-232.

Values come from Pioneer's RS-232C command list for the 2007 plasma range
(PDP-4280XD / PDP-428XD). Commands are ASCII, framed as
``STX + "**" + command [+ 3-digit parameter] + ETX`` with ID ``**`` for
consumer displays.
"""

from __future__ import annotations

from enum import Enum

DEFAULT_BAUD = 9600

# Volume is a 3-digit raw value (000-060); HA exposes it as 0.0-1.0.
VOLUME_RAW_MIN = 0
VOLUME_RAW_MAX = 60


class InputSource(Enum):
    """Input selection (``INP Sxx``). Value is the parameter as an int."""

    INPUT_1 = 1
    INPUT_2 = 2
    INPUT_3 = 3
    INPUT_4 = 4
    INPUT_5 = 5
    INPUT_6 = 6
    INPUT_7 = 7
    PC = 8


INPUT_BY_CODE: dict[int, InputSource] = {src.value: src for src in InputSource}

INPUT_SOURCE_SLUGS: dict[InputSource, str] = {
    InputSource.INPUT_1: "input_1",
    InputSource.INPUT_2: "input_2",
    InputSource.INPUT_3: "input_3",
    InputSource.INPUT_4: "input_4",
    InputSource.INPUT_5: "input_5",
    InputSource.INPUT_6: "input_6",
    InputSource.INPUT_7: "input_7",
    InputSource.PC: "pc",
}
SLUG_TO_INPUT: dict[str, InputSource] = {
    slug: src for src, slug in INPUT_SOURCE_SLUGS.items()
}


class AvSelection(Enum):
    """AV selection (``AVS Sxx``) — Pioneer's picture presets."""

    STANDARD = 1
    DYNAMIC = 2
    MOVIE = 3
    GAME = 4
    PURE = 6
    USER = 7
    ISF_DAY = 8
    ISF_NIGHT = 9
    OPTIMUM = 10


AV_BY_CODE: dict[int, AvSelection] = {src.value: src for src in AvSelection}

AV_SLUGS: dict[AvSelection, str] = {
    AvSelection.STANDARD: "standard",
    AvSelection.DYNAMIC: "dynamic",
    AvSelection.MOVIE: "movie",
    AvSelection.GAME: "game",
    AvSelection.PURE: "pure",
    AvSelection.USER: "user",
    AvSelection.ISF_DAY: "isf_day",
    AvSelection.ISF_NIGHT: "isf_night",
    AvSelection.OPTIMUM: "optimum",
}
SLUG_TO_AV: dict[str, AvSelection] = {slug: src for src, slug in AV_SLUGS.items()}


class ScreenSize(Enum):
    """Screen size / aspect (``SZM Sxx``)."""

    FOUR_THREE = 1
    FULL = 2
    ZOOM = 3
    CINEMA = 4
    WIDE = 5


SCREEN_SIZE_BY_CODE: dict[int, ScreenSize] = {src.value: src for src in ScreenSize}

SCREEN_SIZE_SLUGS: dict[ScreenSize, str] = {
    ScreenSize.FOUR_THREE: "four_three",
    ScreenSize.FULL: "full",
    ScreenSize.ZOOM: "zoom",
    ScreenSize.CINEMA: "cinema",
    ScreenSize.WIDE: "wide",
}
SLUG_TO_SCREEN_SIZE: dict[str, ScreenSize] = {
    slug: src for src, slug in SCREEN_SIZE_SLUGS.items()
}


class MultiWindow(Enum):
    """Multi-window / picture-in-picture mode (``MST Sxx``).

    ``MST S08`` swaps the main and sub picture and is an action rather than a
    state, so it is not part of this enum.
    """

    SINGLE = 0
    SPLIT = 1
    PIP_BOTTOM_RIGHT = 2
    PIP_TOP_RIGHT = 3
    PIP_TOP_LEFT = 4
    PIP_BOTTOM_LEFT = 5


MULTI_WINDOW_BY_CODE: dict[int, MultiWindow] = {m.value: m for m in MultiWindow}

MULTI_WINDOW_SLUGS: dict[MultiWindow, str] = {
    MultiWindow.SINGLE: "single",
    MultiWindow.SPLIT: "split",
    MultiWindow.PIP_BOTTOM_RIGHT: "pip_bottom_right",
    MultiWindow.PIP_TOP_RIGHT: "pip_top_right",
    MultiWindow.PIP_TOP_LEFT: "pip_top_left",
    MultiWindow.PIP_BOTTOM_LEFT: "pip_bottom_left",
}
SLUG_TO_MULTI_WINDOW: dict[str, MultiWindow] = {
    slug: src for src, slug in MULTI_WINDOW_SLUGS.items()
}

# ``MST S08`` swaps the main and sub picture (action, not a state).
MULTI_WINDOW_SWAP = 8
