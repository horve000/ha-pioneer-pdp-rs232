"""Constants for the Pioneer PDP RS-232 integration."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry

from .pdp import PioneerDisplay

DOMAIN = "pioneer_pdp_rs232"
LOGGER = logging.getLogger(__package__)

type PioneerConfigEntry = ConfigEntry[PioneerDisplay]
