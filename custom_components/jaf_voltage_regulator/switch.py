from homeassistant.components.switch import SwitchEntity
from homeassistant.helpers.device_registry import DeviceInfo

from .const import REG_POWER_CONTROL, POWER_ON, POWER_OFF, DOMAIN
from .coordinator import JAFVoltageRegulatorCoordinator
from .translations_helper import apply_entity_name, object_id_key

class JAFPowerSwitch(SwitchEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, coordinator: JAFVoltageRegulatorCoordinator, entry_id: str, device_info: DeviceInfo):
        self.coordinator = coordinator
        self._key = "power_control"
        apply_entity_name(self, coordinator, "switch", self._key)
        self._attr_unique_id = f"{entry_id}_power_control"
        self._attr_device_info = device_info
        self._attr_is_on = self._read_state()

    @property
    def suggested_object_id(self) -> str | None:
        # Keep the entity_id stable and English regardless of the display
        # language (_attr_name, when set, would otherwise be slugified into
        # the entity_id too — see JAFBaseNumber for the full explanation).
        return object_id_key("switch", self._key)

    def _read_state(self) -> bool:
        value = self.coordinator.registers.get(REG_POWER_CONTROL, POWER_OFF)
        return value == POWER_ON

    @property
    def is_on(self) -> bool:
        return self._read_state()

    async def async_turn_on(self, **kwargs):
        success = await self.coordinator.write_register(REG_POWER_CONTROL, POWER_ON)
        if success:
            self._attr_is_on = True
            await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs):
        success = await self.coordinator.write_register(REG_POWER_CONTROL, POWER_OFF)
        if success:
            self._attr_is_on = False
            await self.coordinator.async_request_refresh()

    @property
    def available(self) -> bool:
        return True

async def async_setup_entry(hass, entry, async_add_entities):
    """Set up switch platform."""
    coordinator = hass.data[DOMAIN][entry.entry_id]

    switches = []

    if coordinator.version == "v2.0":
        device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            manufacturer="JAF",
            name="JAF22014 Voltage Regulator",
        )
        switches.append(JAFPowerSwitch(coordinator, entry.entry_id, device_info))

    async_add_entities(switches)
