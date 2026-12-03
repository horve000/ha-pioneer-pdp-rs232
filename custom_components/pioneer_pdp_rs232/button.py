"""Button platform for the Pioneer PDP RS-232 integration."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import PioneerConfigEntry
from .entity import PioneerPdpEntity
from .pdp import PioneerDisplay


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: PioneerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Pioneer PDP buttons."""
    display = config_entry.runtime_data
    async_add_entities([PioneerPipSwapButton(display, config_entry)])


class PioneerPipSwapButton(PioneerPdpEntity, ButtonEntity):
    """Swap the PiP main and sub picture (``MST S08``)."""

    _attr_icon = "mdi:swap-horizontal"

    def __init__(
        self, display: PioneerDisplay, config_entry: PioneerConfigEntry
    ) -> None:
        super().__init__(display, config_entry, "pip_swap")

    async def async_press(self) -> None:
        """Swap the main and sub picture."""
        await self._display.swap_multi_window()
