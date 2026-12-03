"""Pioneer PDP RS-232 control library.

A small async driver that speaks Pioneer's RS-232 plasma protocol and exposes a
push-based state model. Used by the Home Assistant integration; it has no Home
Assistant dependency.
"""

from .const import (
    AV_BY_CODE,
    AV_SLUGS,
    DEFAULT_BAUD,
    INPUT_BY_CODE,
    INPUT_SOURCE_SLUGS,
    MULTI_WINDOW_BY_CODE,
    MULTI_WINDOW_SLUGS,
    MULTI_WINDOW_SWAP,
    SCREEN_SIZE_BY_CODE,
    SCREEN_SIZE_SLUGS,
    SLUG_TO_AV,
    SLUG_TO_INPUT,
    SLUG_TO_MULTI_WINDOW,
    SLUG_TO_SCREEN_SIZE,
    VOLUME_RAW_MAX,
    VOLUME_RAW_MIN,
    AvSelection,
    InputSource,
    MultiWindow,
    ScreenSize,
)
from .display import MODELS, PDP_4280XD, DisplayModel, DisplayState, PioneerDisplay

__all__ = [
    "AV_BY_CODE",
    "AV_SLUGS",
    "DEFAULT_BAUD",
    "INPUT_BY_CODE",
    "INPUT_SOURCE_SLUGS",
    "MODELS",
    "MULTI_WINDOW_BY_CODE",
    "MULTI_WINDOW_SLUGS",
    "MULTI_WINDOW_SWAP",
    "PDP_4280XD",
    "SCREEN_SIZE_BY_CODE",
    "SCREEN_SIZE_SLUGS",
    "SLUG_TO_AV",
    "SLUG_TO_INPUT",
    "SLUG_TO_MULTI_WINDOW",
    "SLUG_TO_SCREEN_SIZE",
    "VOLUME_RAW_MAX",
    "VOLUME_RAW_MIN",
    "AvSelection",
    "DisplayModel",
    "DisplayState",
    "InputSource",
    "MultiWindow",
    "PioneerDisplay",
    "ScreenSize",
]
