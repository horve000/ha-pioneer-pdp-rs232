"""The Pioneer PDP RS-232 integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_DEVICE, Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryNotReady

from .const import LOGGER, PioneerConfigEntry
from .pdp import DisplayState, PioneerDisplay

PLATFORMS = [
    Platform.BUTTON,
    Platform.MEDIA_PLAYER,
    Platform.SELECT,
    Platform.SENSOR,
]


async def async_setup_entry(hass: HomeAssistant, entry: PioneerConfigEntry) -> bool:
    """Set up Pioneer PDP RS-232 from a config entry."""
    port = entry.data[CONF_DEVICE]
    display = PioneerDisplay(port)

    try:
        # Connect only. Sending anything here would wake the display from
        # standby; state is restored from HA's last state and refreshed as soon
        # as the panel is actually on.
        await display.connect()
    except (ConnectionError, OSError, TimeoutError) as err:
        LOGGER.error("Error connecting to Pioneer display at %s: %s", port, err)
        if display.connected:
            await display.disconnect()
        raise ConfigEntryNotReady from err

    entry.runtime_data = display

    @callback
    def _on_disconnect(state: DisplayState | None) -> None:
        # Reload only if still loaded; disconnect() during removal fires this too.
        if state is None and entry.state is ConfigEntryState.LOADED:
            LOGGER.warning("Pioneer display disconnected, reloading config entry")
            hass.config_entries.async_schedule_reload(entry.entry_id)

    entry.async_on_unload(display.subscribe(_on_disconnect))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: PioneerConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        await entry.runtime_data.disconnect()
    return unload_ok
