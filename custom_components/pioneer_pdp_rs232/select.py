"""Select platform for the Pioneer PDP RS-232 integration."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import PioneerConfigEntry
from .entity import PioneerPdpEntity
from .pdp import (
    AV_SLUGS,
    MULTI_WINDOW_SLUGS,
    SCREEN_SIZE_SLUGS,
    SLUG_TO_AV,
    SLUG_TO_MULTI_WINDOW,
    SLUG_TO_SCREEN_SIZE,
    AvSelection,
    MultiWindow,
    PioneerDisplay,
    ScreenSize,
)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: PioneerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Pioneer PDP select entities."""
    display = config_entry.runtime_data
    async_add_entities(
        [
            PioneerPictureModeSelect(display, config_entry),
            PioneerPipSelect(display, config_entry),
            PioneerScreenSizeSelect(display, config_entry),
        ]
    )


class PioneerPictureModeSelect(PioneerPdpEntity, SelectEntity):
    """The picture mode (Pioneer's AV selection)."""

    _attr_icon = "mdi:palette"

    def __init__(
        self, display: PioneerDisplay, config_entry: PioneerConfigEntry
    ) -> None:
        super().__init__(display, config_entry, "picture_mode")
        self._attr_options = [AV_SLUGS[mode] for mode in AvSelection]

    def _update_attributes(self) -> None:
        picture_mode = self._display.state.av_selection
        self._attr_current_option = (
            AV_SLUGS.get(picture_mode) if picture_mode else None
        )

    async def async_select_option(self, option: str) -> None:
        """Select a picture mode."""
        await self._display.select_av_selection(SLUG_TO_AV[option])


class PioneerPipSelect(PioneerPdpEntity, SelectEntity):
    """Picture-in-picture / multi-window mode (Pioneer's ``MST``)."""

    _attr_icon = "mdi:picture-in-picture-bottom-right"

    def __init__(
        self, display: PioneerDisplay, config_entry: PioneerConfigEntry
    ) -> None:
        super().__init__(display, config_entry, "pip")
        self._attr_options = [MULTI_WINDOW_SLUGS[mode] for mode in MultiWindow]

    def _update_attributes(self) -> None:
        mode = self._display.state.multi_window
        self._attr_current_option = MULTI_WINDOW_SLUGS.get(mode) if mode else None

    async def async_select_option(self, option: str) -> None:
        """Select a PiP / multi-window mode."""
        await self._display.select_multi_window(SLUG_TO_MULTI_WINDOW[option])


class PioneerScreenSizeSelect(PioneerPdpEntity, SelectEntity):
    """The screen size (aspect) setting."""

    _attr_icon = "mdi:aspect-ratio"

    def __init__(
        self, display: PioneerDisplay, config_entry: PioneerConfigEntry
    ) -> None:
        super().__init__(display, config_entry, "screen_size")
        self._attr_options = [SCREEN_SIZE_SLUGS[mode] for mode in ScreenSize]

    def _update_attributes(self) -> None:
        screen_size = self._display.state.screen_size
        self._attr_current_option = (
            SCREEN_SIZE_SLUGS.get(screen_size) if screen_size else None
        )

    async def async_select_option(self, option: str) -> None:
        """Select a screen size."""
        await self._display.select_screen_size(SLUG_TO_SCREEN_SIZE[option])
