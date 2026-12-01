"""Sensor platform for JAF Voltage Regulator."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers import translation

from .const import (
    DOMAIN,
    POWER_STATES,
    TEMP_LOGICS,
    WORK_MODES,
    REG_POWER_CONTROL,
)
from .coordinator import JAFVoltageRegulatorCoordinator
from .translations_helper import apply_entity_name, get_state_label, object_id_key

async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up sensors from a config entry."""
    coordinator: JAFVoltageRegulatorCoordinator = hass.data[DOMAIN][entry.entry_id]
    
    # Get translations
    i18n = await translation.async_get_translations(
        hass, hass.config.language, "entity", [DOMAIN]
    )

    device_info = DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        manufacturer="JAF",
        name="JAF22014 Voltage Regulator",
    )
    entry_id = entry.entry_id
    
    sensors = [
        JFATemperatureSensor(coordinator, entry_id, "current_temp", "°C", "mdi:thermometer", device_info, i18n),
        JFATemperatureSensor(coordinator, entry_id, "temp_low_limit", "°C", "mdi:thermometer-low", device_info, i18n),
        JFATemperatureSensor(coordinator, entry_id, "temp_high_limit", "°C", "mdi:thermometer-high", device_info, i18n),
        JFARegisterSensor(coordinator, entry_id, "modbus_address", "mdi:identifier", device_info, i18n),
        JFAEnumSensor(coordinator, entry_id, "work_mode", WORK_MODES, "mdi:cog", device_info, i18n),
        JFARegisterSensor(coordinator, entry_id, "output_low_limit", "mdi:gauge", device_info, i18n),
        JFAEnumSensor(coordinator, entry_id, "temp_control_logic", TEMP_LOGICS, "mdi:swap-vertical", device_info, i18n),
        JFARegisterSensor(coordinator, entry_id, "output_calibration", "mdi:wrench", device_info, i18n),
        JFARotationSensor(coordinator, entry_id, "output_gear", "mdi:fan", device_info, i18n),
    ]
    
    # Add power control for v2.0
    if coordinator.version == "v2.0":
        sensors.append(
            JFAEnumSensor(coordinator, entry_id, "power_control", POWER_STATES, "mdi:power", device_info, i18n)
        )
    
    async_add_entities(sensors)

class JFABaseSensor(SensorEntity):
    """Base sensor for JAF Voltage Regulator."""
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(
        self,
        coordinator: JAFVoltageRegulatorCoordinator,
        entry_id: str,
        key: str,
        icon: str,
        device_info: DeviceInfo,
        i18n: dict,
    ):
        """Initialize sensor."""
        self.coordinator = coordinator
        self._key = key
        self._attr_unique_id = f"jaf_voltage_regulator_{entry_id}_{key}"
        self._attr_icon = icon
        self._attr_device_info = device_info
        apply_entity_name(self, coordinator, "sensor", key)

    @property
    def suggested_object_id(self) -> str | None:
        # Keep the entity_id stable and English regardless of the display
        # language (_attr_name, when set, would otherwise be slugified into
        # the entity_id too — see JAFBaseNumber for the full explanation).
        # Uses the full English name, not the (often abbreviated) technical
        # key, so entity_ids match what translation_key would have produced
        # (e.g. "current_temperature", not "current_temp").
        return object_id_key("sensor", self._key)

    @property
    def available(self) -> bool:
        """Return True if entity is available."""
        return self.coordinator.last_update_success and self._key in self.coordinator.data
    
    async def async_added_to_hass(self) -> None:
        """When entity is added to hass."""
        await super().async_added_to_hass()
        self.async_on_remove(
            self.coordinator.async_add_listener(self.async_write_ha_state)
        )
    
    async def async_update(self) -> None:
        """Update entity state."""
        await self.coordinator.async_request_refresh()

class JFATemperatureSensor(JFABaseSensor):
    """Temperature sensor for JAF Voltage Regulator."""
    
    def __init__(self, coordinator, entry_id, key, unit, icon, device_info, i18n):
        super().__init__(coordinator, entry_id, key, icon, device_info, i18n)
        self._attr_native_unit_of_measurement = unit
    
    @property
    def native_value(self):
        return self.coordinator.data.get(self._key)

class JFARegisterSensor(JFABaseSensor):
    """Register value sensor for JAF Voltage Regulator."""
    
    @property
    def native_value(self):
        """Return sensor value."""
        return self.coordinator.data.get(self._key)

class JFAEnumSensor(JFABaseSensor):
    """Enumeration sensor for JAF Voltage Regulator."""
    
    def __init__(
        self,
        coordinator: JAFVoltageRegulatorCoordinator,
        entry_id,
        key: str,
        states: dict,
        icon: str,
        device_info: DeviceInfo,
        i18n: dict,
    ):
        """
        Initialize sensor.
        
        Args:
            coordinator: Data coordinator
            key: Data key for this sensor
            states: Dictionary of possible states
            icon: Icon for the sensor
            device_info: Device information
            i18n: Translation dictionary
        """
        super().__init__(coordinator, entry_id, key, icon, device_info, i18n)
        self._states = states
        
        # Create translation mapping
        self._translation_mapping = {}
        state_prefix = f"component.{DOMAIN}.state.{key}."
        for trans_key, trans_value in i18n.items():
            if trans_key.startswith(state_prefix):
                state_value = trans_key.replace(state_prefix, "")
                try:
                    self._translation_mapping[int(state_value)] = trans_value
                except ValueError:
                    self._translation_mapping[state_value] = trans_value
    
    @property
    def native_value(self):
        """Return translated sensor value."""
        value = self.coordinator.data.get(self._key)

        # An explicit language override takes priority over Home Assistant's
        # own (system-language-driven) translations.
        if self.coordinator.language != "auto":
            label = get_state_label(self.coordinator.resolved_language, self._key, value)
            if label is not None:
                return label

        # First try to get translated value
        if value in self._translation_mapping:
            return self._translation_mapping[value]
        
        # Then try to get from states dictionary
        if value in self._states:
            return self._states[value]
        
        # Fallback to string representation
        return str(value)

class JFARotationSensor(JFABaseSensor):
    """Rotation speed sensor in rot/s."""

    def __init__(self, coordinator, entry_id, key, icon, device_info, i18n):
        super().__init__(coordinator, entry_id, key, icon, device_info, i18n)
        self._attr_native_unit_of_measurement = "% rot"

    @property
    def native_value(self):
        return self.coordinator.data.get(self._key)