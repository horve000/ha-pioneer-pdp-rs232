"""Media player platform for the Pioneer PDP RS-232 integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components.media_player import (
    MediaPlayerDeviceClass,
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
)
from homeassistant.core import HomeAssistant, SupportsResponse, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv, entity_platform
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import DOMAIN, PioneerConfigEntry
from .pdp import (
    AV_SLUGS,
    INPUT_SOURCE_SLUGS,
    SLUG_TO_AV,
    SLUG_TO_INPUT,
    VOLUME_RAW_MAX,
    DisplayState,
    PioneerDisplay,
)

SERVICE_SEND_COMMAND = "send_command"
ATTR_COMMAND = "command"
ATTR_TIMEOUT = "timeout"


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: PioneerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Pioneer PDP media player."""
    display = config_entry.runtime_data
    async_add_entities([PioneerPdpMediaPlayer(display, config_entry)])

    # Action to send an arbitrary frame to the display and return any replies.
    entity_platform.async_get_current_platform().async_register_entity_service(
        SERVICE_SEND_COMMAND,
        {
            vol.Required(ATTR_COMMAND): cv.string,
            vol.Optional(ATTR_TIMEOUT, default=1.0): vol.All(
                vol.Coerce(float), vol.Range(min=0.1, max=5.0)
            ),
        },
        "async_send_command",
        supports_response=SupportsResponse.OPTIONAL,
    )


class PioneerPdpMediaPlayer(MediaPlayerEntity, RestoreEntity):
    """A Pioneer PDP plasma display controlled over RS-232."""

    _attr_device_class = MediaPlayerDeviceClass.TV
    _attr_has_entity_name = True
    _attr_translation_key = "tv"
    _attr_should_poll = False
    _attr_name = None

    def __init__(
        self,
        display: PioneerDisplay,
        config_entry: PioneerConfigEntry,
    ) -> None:
        """Initialize the media player."""
        self._display = display
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, config_entry.entry_id)},
            manufacturer="Pioneer",
            model=display.model.name,
            name=display.model.name,
        )
        self._attr_unique_id = f"{config_entry.entry_id}_tv"

        self._attr_source_list = sorted(INPUT_SOURCE_SLUGS.values())
        self._attr_sound_mode_list = list(AV_SLUGS.values())
        self._attr_supported_features = (
            MediaPlayerEntityFeature.TURN_ON
            | MediaPlayerEntityFeature.TURN_OFF
            | MediaPlayerEntityFeature.VOLUME_SET
            | MediaPlayerEntityFeature.VOLUME_STEP
            | MediaPlayerEntityFeature.VOLUME_MUTE
            | MediaPlayerEntityFeature.SELECT_SOURCE
            | MediaPlayerEntityFeature.SELECT_SOUND_MODE
        )

        self._async_update_from_state()

    async def async_added_to_hass(self) -> None:
        """Subscribe to updates and restore the last known power state.

        There is no power-status query in the protocol, so a restart would
        otherwise show the panel as unknown. Never send a frame here: it would
        wake the display.
        """
        await super().async_added_to_hass()
        self.async_on_remove(self._display.subscribe(self._async_on_state_update))

        last_state = await self.async_get_last_state()
        if last_state is None or last_state.state not in (
            MediaPlayerState.ON,
            MediaPlayerState.OFF,
        ):
            return
        self._display.set_optimistic_power(last_state.state == MediaPlayerState.ON)

    @callback
    def _async_on_state_update(self, state: DisplayState | None) -> None:
        """Handle a state update from the display."""
        if state is None:
            self._attr_available = False
        else:
            self._attr_available = True
            self._async_update_from_state()
        self.async_write_ha_state()

    @callback
    def _async_update_from_state(self) -> None:
        """Refresh entity attributes from the shared display state."""
        state = self._display.state
        if state.power is None:
            self._attr_state = None
        else:
            self._attr_state = (
                MediaPlayerState.ON if state.power else MediaPlayerState.OFF
            )

        self._attr_source = (
            INPUT_SOURCE_SLUGS.get(state.source) if state.source else None
        )

        if state.volume_raw is not None:
            self._attr_volume_level = (
                min(state.volume_raw, VOLUME_RAW_MAX) / VOLUME_RAW_MAX
            )
        else:
            self._attr_volume_level = None

        self._attr_is_volume_muted = state.mute
        self._attr_sound_mode = (
            AV_SLUGS.get(state.av_selection) if state.av_selection else None
        )

    async def async_turn_on(self) -> None:
        """Turn the display on."""
        await self._display.power_on()

    async def async_turn_off(self) -> None:
        """Put the display into standby."""
        await self._display.power_off()

    async def async_set_volume_level(self, volume: float) -> None:
        """Set volume level, range 0..1."""
        await self._display.set_volume(round(volume * VOLUME_RAW_MAX))

    async def async_volume_up(self) -> None:
        """Volume up one step."""
        await self._display.volume_up()

    async def async_volume_down(self) -> None:
        """Volume down one step."""
        await self._display.volume_down()

    async def async_mute_volume(self, mute: bool) -> None:
        """Mute or unmute."""
        await self._display.set_mute(mute)

    async def async_select_source(self, source: str) -> None:
        """Select an input by its slug."""
        input_source = SLUG_TO_INPUT.get(source)
        if input_source is None:
            raise HomeAssistantError(f"Invalid source: {source}")
        await self._display.select_input(input_source)

    async def async_select_sound_mode(self, sound_mode: str) -> None:
        """Select an AV selection (picture preset)."""
        value = SLUG_TO_AV.get(sound_mode)
        if value is None:
            raise HomeAssistantError(f"Invalid sound mode: {sound_mode}")
        await self._display.select_av_selection(value)

    async def async_send_command(
        self, command: str, timeout: float = 1.0
    ) -> dict[str, Any]:
        """Send a raw command to the display and return any reply frames."""
        replies = await self._display.send_and_collect(command, timeout)
        return {"command": command, "replies": replies}
