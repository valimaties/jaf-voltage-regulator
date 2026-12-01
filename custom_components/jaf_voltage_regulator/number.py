"""Number platform for JAF Voltage Regulator."""
from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    DOMAIN,
    REG_TEMP_LOW_LIMIT,
    REG_TEMP_HIGH_LIMIT,
    REG_OUTPUT_LOW_LIMIT,
)
from .coordinator import JAFVoltageRegulatorCoordinator
from .translations_helper import apply_entity_name, object_id_key


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up writable number entities from a config entry."""
    coordinator: JAFVoltageRegulatorCoordinator = hass.data[DOMAIN][entry.entry_id]

    device_info = DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        manufacturer="JAF",
        name="JAF22014 Voltage Regulator",
    )
    entry_id = entry.entry_id

    numbers = [
        JAFTempLimitNumber(
            coordinator, entry_id, "temp_low_limit", REG_TEMP_LOW_LIMIT,
            device_info, min_value=2, max_value=98,
        ),
        JAFTempLimitNumber(
            coordinator, entry_id, "temp_high_limit", REG_TEMP_HIGH_LIMIT,
            device_info, min_value=3, max_value=99,
        ),
        JAFOutputLowLimitNumber(coordinator, entry_id, device_info),
        JAFModbusAddressNumber(coordinator, entry_id, device_info),
        JAFManualOutputGearNumber(coordinator, entry_id, device_info),
    ]

    async_add_entities(numbers)


class JAFBaseNumber(NumberEntity):
    """Base writable number entity for JAF Voltage Regulator."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_mode = NumberMode.BOX

    def __init__(
        self,
        coordinator: JAFVoltageRegulatorCoordinator,
        entry_id: str,
        key: str,
        device_info: DeviceInfo,
        data_key: str | None = None,
    ):
        self.coordinator = coordinator
        self._key = key
        # Some controls (e.g. the manual output gear override) don't have
        # their own entry in coordinator.data and instead reflect/drive a
        # differently-named register value.
        self._data_key = data_key or key
        self._attr_unique_id = f"jaf_voltage_regulator_{entry_id}_{key}_number"
        self._attr_device_info = device_info
        apply_entity_name(self, coordinator, "number", key)

    @property
    def suggested_object_id(self) -> str | None:
        # Home Assistant derives a new entity's entity_id from its display
        # name at creation time. When apply_entity_name() sets _attr_name
        # directly (explicit language override), that name — e.g. "Temperatură
        # curentă" — would otherwise get slugified straight into the
        # entity_id (sensor.jaf22014_..._temperatura_curenta). Overriding
        # this property bypasses that entirely, so entity_id always stays a
        # stable, English slug — based on the full English name (not the
        # often-abbreviated technical key), regardless of the chosen
        # display language.
        return object_id_key("number", self._key)

    @property
    def available(self) -> bool:
        """Return True if entity is available."""
        return self.coordinator.last_update_success and self._data_key in self.coordinator.data

    async def async_added_to_hass(self) -> None:
        """When entity is added to hass."""
        await super().async_added_to_hass()
        self.async_on_remove(
            self.coordinator.async_add_listener(self.async_write_ha_state)
        )


class JAFTempLimitNumber(JAFBaseNumber):
    """Writable temperature threshold (low or high limit)."""

    _attr_native_unit_of_measurement = "°C"
    _attr_native_step = 1

    def __init__(self, coordinator, entry_id, key, register, device_info, min_value, max_value):
        super().__init__(coordinator, entry_id, key, device_info)
        self._register = register
        self._attr_native_min_value = min_value
        self._attr_native_max_value = max_value

    @property
    def native_value(self):
        return self.coordinator.data.get(self._key)

    async def async_set_native_value(self, value: float) -> None:
        # Matches apply_all_settings(): the value is written to the register
        # as-is, the same way the options-flow-configured limit is.
        if await self.coordinator.write_register(self._register, int(value)):
            await self.coordinator.async_request_refresh()


class JAFOutputLowLimitNumber(JAFBaseNumber):
    """Writable minimum effective output gear (percentage)."""

    _attr_native_unit_of_measurement = "%"
    _attr_native_step = 1
    _attr_native_min_value = 20
    _attr_native_max_value = 80
    _attr_icon = "mdi:gauge"

    def __init__(self, coordinator, entry_id, device_info):
        super().__init__(coordinator, entry_id, "output_low_limit", device_info)

    @property
    def native_value(self):
        return self.coordinator.data.get(self._key)

    async def async_set_native_value(self, value: float) -> None:
        if await self.coordinator.write_register(REG_OUTPUT_LOW_LIMIT, int(value)):
            await self.coordinator.async_request_refresh()


class JAFModbusAddressNumber(JAFBaseNumber):
    """Writable Modbus slave address.

    Changing this also updates the live connection and persists the new
    address into the config entry, so the integration keeps talking to the
    device afterwards (see JAFVoltageRegulatorCoordinator.async_set_modbus_address).
    """

    _attr_native_step = 1
    _attr_native_min_value = 1
    _attr_native_max_value = 254
    _attr_icon = "mdi:identifier"

    def __init__(self, coordinator, entry_id, device_info):
        super().__init__(coordinator, entry_id, "modbus_address", device_info)

    @property
    def native_value(self):
        return self.coordinator.data.get(self._key)

    async def async_set_native_value(self, value: float) -> None:
        if await self.coordinator.async_set_modbus_address(int(value)):
            await self.coordinator.async_request_refresh()


class JAFManualOutputGearNumber(JAFBaseNumber):
    """Forces a fixed output gear, overriding the device's own temperature
    control until "Resume Temperature Control" is pressed.

    Per the manual, the device only accepts 0 or 20-80 for this register;
    other values in between are rejected by the device itself.
    """

    _attr_native_unit_of_measurement = "%"
    _attr_native_step = 1
    _attr_native_min_value = 0
    _attr_native_max_value = 80
    _attr_icon = "mdi:fan-chevron-up"

    def __init__(self, coordinator, entry_id, device_info):
        super().__init__(
            coordinator, entry_id, "manual_output_gear", device_info, data_key="output_gear"
        )

    @property
    def native_value(self):
        return self.coordinator.data.get(self._data_key)

    async def async_set_native_value(self, value: float) -> None:
        if await self.coordinator.async_set_manual_output_gear(int(value)):
            await self.coordinator.async_request_refresh()
