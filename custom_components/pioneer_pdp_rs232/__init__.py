"""The Pioneer PDP RS-232 integration."""

from __future__ import annotations

try:  # Home Assistant 2026.12 ships probatio in place of voluptuous
    import probatio as vol
except ImportError:  # pragma: no cover - older Home Assistant
    import voluptuous as vol

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_DEVICE, Platform
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import ConfigEntryNotReady, ServiceValidationError
from homeassistant.helpers import config_validation as cv, entity_registry as er
from homeassistant.helpers.service import async_register_admin_service

from .const import DOMAIN, LOGGER, PioneerConfigEntry
from .pdp import DisplayState, PioneerDisplay

PLATFORMS = [
    Platform.BUTTON,
    Platform.MEDIA_PLAYER,
    Platform.SELECT,
    Platform.SENSOR,
]

SERVICE_SEND_COMMAND = "send_command"
ATTR_COMMAND = "command"
ATTR_TIMEOUT = "timeout"
MAX_COMMAND_LENGTH = 32


def _validate_command(command: str) -> str:
    """Reject anything that could smuggle a second frame into one call."""
    if not command:
        raise vol.Invalid("Command must not be empty")
    if len(command) > MAX_COMMAND_LENGTH:
        raise vol.Invalid(
            f"Command must be at most {MAX_COMMAND_LENGTH} characters"
        )
    if any(ord(char) < 0x20 or ord(char) > 0x7E for char in command):
        raise vol.Invalid(
            "Command must be printable ASCII; STX, ETX and other control "
            "characters are not allowed"
        )
    return command


SEND_COMMAND_SCHEMA = vol.Schema(
    {
        vol.Required("entity_id"): cv.entity_ids,
        vol.Required(ATTR_COMMAND): vol.All(cv.string, _validate_command),
        vol.Optional(ATTR_TIMEOUT, default=1.0): vol.All(
            vol.Coerce(float), vol.Range(min=0.1, max=5.0)
        ),
    }
)


async def _async_send_command(call: ServiceCall) -> ServiceResponse:
    """Send one raw command to the display behind the targeted entity."""
    hass = call.hass
    entity_ids: list[str] = call.data["entity_id"]
    if len(entity_ids) != 1:
        raise ServiceValidationError("Target exactly one Pioneer PDP entity")

    registry = er.async_get(hass)
    registry_entry = registry.async_get(entity_ids[0])
    if registry_entry is None or registry_entry.config_entry_id is None:
        raise ServiceValidationError(
            f"{entity_ids[0]} is not a Pioneer PDP entity"
        )

    entry = hass.config_entries.async_get_entry(registry_entry.config_entry_id)
    if (
        entry is None
        or entry.domain != DOMAIN
        or entry.state is not ConfigEntryState.LOADED
        or not isinstance(entry.runtime_data, PioneerDisplay)
    ):
        raise ServiceValidationError("Pioneer PDP display is not available")

    command: str = call.data[ATTR_COMMAND]
    replies = await entry.runtime_data.send_and_collect(
        command, call.data[ATTR_TIMEOUT]
    )
    return {"command": command, "replies": replies}


def _async_register_services(hass: HomeAssistant) -> None:
    """Register the admin-only send_command action once."""
    if hass.services.has_service(DOMAIN, SERVICE_SEND_COMMAND):
        return
    async_register_admin_service(
        hass,
        DOMAIN,
        SERVICE_SEND_COMMAND,
        _async_send_command,
        schema=SEND_COMMAND_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )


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

    _async_register_services(hass)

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
