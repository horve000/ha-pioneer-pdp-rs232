"""Sensor platform for the Pioneer PDP RS-232 integration."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.const import EntityCategory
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
    """Set up the Pioneer PDP sensors."""
    display = config_entry.runtime_data
    async_add_entities([PioneerLastResponseSensor(display, config_entry)])


class PioneerLastResponseSensor(PioneerPdpEntity, SensorEntity):
    """The last frame received from the display (diagnostic)."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:console-line"

    def __init__(
        self, display: PioneerDisplay, config_entry: PioneerConfigEntry
    ) -> None:
        super().__init__(display, config_entry, "last_response")

    def _update_attributes(self) -> None:
        response = self._display.state.last_response
        self._attr_native_value = response[:255] if response else None
