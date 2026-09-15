"""The JAF Voltage Regulator integration."""
from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from .const import DEFAULT_SCAN_INTERVAL, DOMAIN, SUPPORTED_LANGUAGES
from .coordinator import JAFVoltageRegulatorCoordinator
from .translations_helper import preload_language
from homeassistant.exceptions import (
    ConfigEntryAuthFailed,
    ConfigEntryError,
    ConfigEntryNotReady,
    HomeAssistantError,
)

logger = logging.getLogger(__name__)

PLATFORMS = ["sensor", "switch", "button", "number", "select"]

async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up from a config entry."""
    hass.data.setdefault(DOMAIN, {})
    
    # Create coordinator instance
    coordinator = JAFVoltageRegulatorCoordinator(hass, entry)
    try:
        await coordinator.async_config_entry_first_refresh()
    except ConfigEntryNotReady:
        await coordinator.async_shutdown()
        raise
    except Exception as e:
        logger.exception("❌ Unexpected error in setup: %s", e)
        await coordinator.async_shutdown()
        raise ConfigEntryNotReady from e

    
    # await translation.async_get_translations(hass, "en", "entity")
    
    # Store coordinator BEFORE setting up platforms
    hass.data[DOMAIN][entry.entry_id] = coordinator
    logger.debug(f"hass.data[{DOMAIN}] = {hass.data.get(DOMAIN)}")

    await coordinator.apply_all_settings()

    # Warm the bundled-translations cache off the event loop before any
    # entity is constructed: entities read it synchronously (from __init__/
    # properties), and reading files directly on the event loop is not
    # allowed and was crashing platform setup.
    for lang in SUPPORTED_LANGUAGES:
        await hass.async_add_executor_job(preload_language, lang)

    # Note: options changes are handled by scheduling a reload from the
    # options flow itself (config_flow.py), not via an entry update listener.
    # Combining both is deprecated by Home Assistant (error from 2026.12) and
    # setup already applies settings + refreshes on every reload, so a
    # listener would be redundant.

    # Forward the setup to all platforms
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    return True

async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    if unload_ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unload_ok