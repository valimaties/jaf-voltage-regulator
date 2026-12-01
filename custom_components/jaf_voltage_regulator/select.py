"""Select platform for JAF Voltage Regulator."""
from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    DOMAIN,
    REG_WORK_MODE,
    REG_TEMP_CONTROL_LOGIC,
    REG_OUTPUT_CALIBRATION,
    WORK_MODES,
    TEMP_LOGICS,
    OUTPUT_CALIBRATION_OPTIONS,
)
from .coordinator import JAFVoltageRegulatorCoordinator
from .translations_helper import apply_entity_name, get_state_label, object_id_key


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up writable select entities from a config entry."""
    coordinator: JAFVoltageRegulatorCoordinator = hass.data[DOMAIN][entry.entry_id]

    device_info = DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        manufacturer="JAF",
        name="JAF22014 Voltage Regulator",
    )
    entry_id = entry.entry_id

    selects = [
        JAFMappedSelect(
            coordinator, entry_id, "work_mode", REG_WORK_MODE, WORK_MODES, device_info,
        ),
        JAFMappedSelect(
            coordinator, entry_id, "temp_control_logic", REG_TEMP_CONTROL_LOGIC,
            TEMP_LOGICS, device_info,
        ),
        JAFMappedSelect(
            coordinator, entry_id, "output_calibration", REG_OUTPUT_CALIBRATION,
            OUTPUT_CALIBRATION_OPTIONS, device_info,
        ),
    ]

    async_add_entities(selects)


class JAFMappedSelect(SelectEntity):
    """Writable select backed by a register with a fixed value<->label map."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(
        self,
        coordinator: JAFVoltageRegulatorCoordinator,
        entry_id: str,
        key: str,
        register: int,
        value_map: dict,
        device_info: DeviceInfo,
    ):
        self.coordinator = coordinator
        self._key = key
        self._register = register

        if coordinator.language != "auto":
            # An explicit language override takes priority over the
            # hardcoded (English) default labels in value_map.
            lang = coordinator.resolved_language
            self._value_to_label = {
                value: get_state_label(lang, key, value) or str(default_label)
                for value, default_label in value_map.items()
            }
        else:
            self._value_to_label = {value: str(label) for value, label in value_map.items()}

        self._label_to_value = {label: value for value, label in self._value_to_label.items()}
        self._attr_options = list(self._label_to_value.keys())
        self._attr_unique_id = f"jaf_voltage_regulator_{entry_id}_{key}_select"
        self._attr_device_info = device_info
        apply_entity_name(self, coordinator, "select", key)

    @property
    def suggested_object_id(self) -> str | None:
        # Keep the entity_id stable and English regardless of the display
        # language (_attr_name, when set, would otherwise be slugified into
        # the entity_id too — see JAFBaseNumber for the full explanation).
        # Uses the full English name, not the (often abbreviated) technical
        # key, so entity_ids match what translation_key would have produced.
        return object_id_key("select", self._key)

    @property
    def available(self) -> bool:
        """Return True if entity is available."""
        return self.coordinator.last_update_success and self._key in self.coordinator.data

    @property
    def current_option(self):
        value = self.coordinator.data.get(self._key)
        return self._value_to_label.get(value)

    async def async_select_option(self, option: str) -> None:
        value = self._label_to_value.get(option)
        if value is None:
            return
        if await self.coordinator.write_register(self._register, value):
            await self.coordinator.async_request_refresh()

    async def async_added_to_hass(self) -> None:
        """When entity is added to hass."""
        await super().async_added_to_hass()
        self.async_on_remove(
            self.coordinator.async_add_listener(self.async_write_ha_state)
        )
