import logging

from homeassistant.components.button import ButtonEntity
from homeassistant.helpers.entity import DeviceInfo

from .const import DOMAIN, REG_RESET, REG_RESET_VALUE
from .translations_helper import apply_entity_name, object_id_key

_LOGGER = logging.getLogger(__name__)

async def async_setup_entry(hass, entry, async_add_entities):
    """Set up the reset and resume-auto buttons from a config entry."""
    hub = hass.data[DOMAIN][entry.entry_id]

    async_add_entities(
        [
            ResetButton(hub, entry.title, entry.entry_id),
            ResumeTemperatureControlButton(hub, entry.entry_id),
        ],
        update_before_add=False,
    )

class ResetButton(ButtonEntity):
    """Button entity to reset the device."""

    def __init__(self, hub, name, entry_id):
        self._hub = hub
        self._key = "reset"
        self._attr_unique_id = f"{entry_id}_reset"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            manufacturer="JAF",
            model="Voltage Regulator",
            name=f"JAF22014 Voltage Regulator"  # numele dispozitivului
        )
        self._attr_has_entity_name = True
        apply_entity_name(self, hub, "button", self._key)

    @property
    def suggested_object_id(self) -> str | None:
        # Keep the entity_id stable and English regardless of the display
        # language (_attr_name, when set, would otherwise be slugified into
        # the entity_id too — see JAFBaseNumber for the full explanation).
        return object_id_key("button", self._key)

    @property
    def available(self):
        """Return True if hub is available."""
        return self._hub.last_update_success

    async def async_press(self):
        """Handle the button press: send reset command."""
        _LOGGER.info("Reset command sent to device. Please wait...")
        
        self._hub._reset_in_progress = True
        self.hass.states.async_set(
            "binary_sensor.jaf_reset_in_progress",
            "on",
            {"friendly_name": "Reset in progress"}
        )

        result = await self._hub.write_register(REG_RESET, REG_RESET_VALUE)

        if result:
            _LOGGER.info("Reset command completed successfully.")
            self.hass.bus.async_fire("jaf_voltage_regulator_reset", {"success": True})
        else:
            _LOGGER.error("Reset command failed.")
            self.hass.bus.async_fire("jaf_voltage_regulator_reset", {"success": False})


class ResumeTemperatureControlButton(ButtonEntity):
    """Button entity to exit manual output override and resume temperature control."""

    def __init__(self, hub, entry_id):
        self._hub = hub
        self._key = "resume_temperature_control"
        self._attr_unique_id = f"{entry_id}_resume_temp_control"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            manufacturer="JAF",
            model="Voltage Regulator",
            name="JAF22014 Voltage Regulator"
        )
        self._attr_has_entity_name = True
        apply_entity_name(self, hub, "button", self._key)
        self._attr_icon = "mdi:thermostat-auto"

    @property
    def suggested_object_id(self) -> str | None:
        # Keep the entity_id stable and English regardless of the display
        # language (_attr_name, when set, would otherwise be slugified into
        # the entity_id too — see JAFBaseNumber for the full explanation).
        return object_id_key("button", self._key)

    @property
    def available(self):
        """Return True if hub is available."""
        return self._hub.last_update_success

    async def async_press(self):
        """Hand output control back to the device's own temperature logic."""
        result = await self._hub.async_resume_temperature_control()

        if result:
            _LOGGER.info("Resumed temperature control.")
            await self._hub.async_request_refresh()
        else:
            _LOGGER.error("Failed to resume temperature control.")
