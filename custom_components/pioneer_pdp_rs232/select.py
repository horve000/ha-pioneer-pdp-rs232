"""Select platform for the Pioneer PDP RS-232 integration."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import PioneerConfigEntry
from .entity import PioneerPdpEntity
from .pdp import (
    SCREEN_SIZE_SLUGS,
    SLUG_TO_SCREEN_SIZE,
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
    async_add_entities([PioneerScreenSizeSelect(display, config_entry)])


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
