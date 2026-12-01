import asyncio
import logging
import time
import pymodbus

from pymodbus.client import AsyncModbusTcpClient, AsyncModbusSerialClient
from datetime import timedelta
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from pymodbus.exceptions import ModbusException
from homeassistant.core import HomeAssistant
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.device_registry import DeviceInfo

from .const import (
    CONNECTION_TYPE_TCP,
    CONNECTION_TYPE_SERIAL,
    DEFAULT_PORT,
    DEFAULT_SLAVE_ID,
    DEFAULT_BAUDRATE,
    DEFAULT_BYTESIZE,
    DEFAULT_PARITY,
    DEFAULT_STOPBITS,
    TEMP_OFFSET,
    DEFAULT_SCAN_INTERVAL,
    MAX_RETRIES,
    RETRY_DELAY,
    REGISTER_MAP,
    REG_TEMP_LOW_LIMIT,
    REG_TEMP_HIGH_LIMIT,
    REG_OUTPUT_LOW_LIMIT,
    REG_OUTPUT_CALIBRATION,
    REG_OUTPUT_GEAR,
    REG_MODBUS_ADDRESS,
    OUTPUT_GEAR_AUTO,
    DEFAULT_TEMP_LOW,
    DEFAULT_TEMP_HIGH,
    DEFAULT_OUTPUT_CAL,
    DEFAULT_OUTPUT_LOW_LIMIT,
    REG_POWER_CONTROL,
    REGISTER_COUNT_V1,
    REGISTER_COUNT_V2,
    DEFAULT_WORKING_MODE,
    DEFAULT_TEMP_CONTROL_LOGIC,
    REG_TEMP_CONTROL_LOGIC,
    WORK_MODE_CONTINUOUS,
    WORK_MODE_SHUTDOWN,
    REG_WORK_MODE,
    TEMP_LOGIC_DIRECT,
    TEMP_LOGIC_INVERSE,
    REG_RESET,
    REG_RESET_VALUE,
    CONF_LANGUAGE,
    DEFAULT_LANGUAGE,
    RESET_COOLDOWN_SECONDS,
)
from .translations_helper import resolve_language

_LOGGER = logging.getLogger(__name__)

class JAFVoltageRegulatorCoordinator(DataUpdateCoordinator):
    """Data update coordinator for JAF Voltage Regulator."""
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry):
        # Convert integer seconds to timedelta
        scan_interval = entry.options.get("scan_interval", DEFAULT_SCAN_INTERVAL)
        update_interval = timedelta(seconds=scan_interval)
        
        super().__init__(
            hass,
            _LOGGER,
            name="JAF Voltage Regulator",
            update_interval=update_interval
        )
        _LOGGER.debug("Initializing coordinator for JAF22014")
        self.entry = entry
        self.hass = hass
        self.registers = {}
        self.is_manual_mode = False
        self.update_options(entry.options)
        self._reset_in_progress = False
        self._reset_started_at: float | None = None
        
        # Initialize connection parameters
        self.connection_type = entry.data["connection_type"]
        self.device_id = entry.data.get("slave_id", DEFAULT_SLAVE_ID)
        self.version = entry.data.get("version", "v1.0")
        self.register_count = REGISTER_COUNT_V1 if self.version == "v1.0" else REGISTER_COUNT_V2
        
        # Initialize Modbus client based on connection type
        if self.connection_type == CONNECTION_TYPE_TCP:
            self.client = AsyncModbusTcpClient(
                host=entry.data["host"],
                port=entry.data.get("port", DEFAULT_PORT),
                timeout=5,
                retries=1
            )
        else:  # Serial connection
            self.client = AsyncModbusSerialClient(
                port=entry.data["port"],
                baudrate=entry.data.get("baudrate", DEFAULT_BAUDRATE),
                bytesize=entry.data.get("bytesize", DEFAULT_BYTESIZE),
                parity=entry.data.get("parity", DEFAULT_PARITY),
                stopbits=entry.data.get("stopbits", DEFAULT_STOPBITS),
                timeout=5,
                retries=1
            )
        
        self._lock = asyncio.Lock()
    
    def update_options(self, options):
        """Update local config from config entry options."""
        self.temp_low_limit = options.get("temp_low_limit", DEFAULT_TEMP_LOW)
        self.temp_high_limit = options.get("temp_high_limit", DEFAULT_TEMP_HIGH)
        self.output_low_limit = options.get("output_low_limit", DEFAULT_OUTPUT_LOW_LIMIT)
        self.output_calibration = options.get("output_calibration", DEFAULT_OUTPUT_CAL)
        self.work_mode = options.get("work_mode", DEFAULT_WORKING_MODE)
        self.temp_control_logic = options.get("temp_control_logic", DEFAULT_TEMP_CONTROL_LOGIC)
        self.language = options.get(CONF_LANGUAGE, DEFAULT_LANGUAGE)

        scan_interval = options.get("scan_interval", DEFAULT_SCAN_INTERVAL)
        self.update_interval = timedelta(seconds=scan_interval)

        _LOGGER.debug(
            "Options updated: temp_low=%s, temp_high=%s, cal=%s, scan_interval=%s, language=%s",
            self.temp_low_limit, self.temp_high_limit, self.output_calibration,
            self.update_interval, self.language
        )

    @property
    def resolved_language(self) -> str:
        """The concrete language ("en"/"ro") to use for entity/state names,
        resolving the "auto" option against Home Assistant's system language."""
        return resolve_language(self.language, self.hass.config.language)

    async def apply_all_settings(self):
        """Scrie toate opțiunile în registre Modbus (dacă e necesar)."""
        await self.write_register(REG_TEMP_LOW_LIMIT, self.temp_low_limit)
        await self.write_register(REG_TEMP_HIGH_LIMIT, self.temp_high_limit)
        await self.write_register(REG_OUTPUT_LOW_LIMIT, self.output_low_limit)
        await self.write_register(REG_OUTPUT_CALIBRATION, self.output_calibration)
        await self.write_register(REG_WORK_MODE, self.work_mode)
        await self.write_register(REG_TEMP_CONTROL_LOGIC, self.temp_control_logic)

    async def async_connect(self):
        """Connect to Modbus device."""
        try:
            if not self.client.connected:
                _LOGGER.debug("Connecting to %s device", self.connection_type)
                await self.client.connect()
                if not self.client.connected:
                    _LOGGER.warning("Failed to connect to device")
                    return False
            return True
        except Exception as e:
            _LOGGER.warning("Connection error: %s", str(e))
            return False

    async def async_shutdown(self):
        """Close the connection."""
        try:
            if self.client.connected:
                close_result = self.client.close()
                # pymodbus 2.x's async clients returned a coroutine from close();
                # 3.x's close() is a plain sync method, so only await if needed.
                if asyncio.iscoroutine(close_result):
                    await close_result
                _LOGGER.debug("Connection closed")
        except Exception as e:
            _LOGGER.error("Error closing connection: %s", str(e))

    async def _read_all_registers(self):
        """Read every register in a single Modbus request.

        Per the JAF22014 protocol (section 7.4.5 of the manual), the device
        only supports reading either exactly one register or the whole block
        starting at address 0 — not arbitrary ranges — so a single
        read_holding_registers(address=0, count=register_count) replaces what
        used to be one request per register.
        """
        for attempt in range(MAX_RETRIES):
            try:
                kwargs = {'address': 0, 'count': self.register_count}
                if pymodbus.__version__.startswith('2'):
                    kwargs['unit'] = self.device_id
                else:
                    kwargs['device_id'] = self.device_id
                response = await self.client.read_holding_registers(**kwargs)

                if hasattr(response, 'isError') and response.isError():
                    raise ModbusException(f"Modbus error: {response}")

                return response.registers

            except Exception as e:
                if not self.client.connected or attempt >= MAX_RETRIES - 1:
                    raise
                _LOGGER.debug("Retrying register block read after error: %s", str(e))
                await asyncio.sleep(RETRY_DELAY)

    async def async_begin_reset(self) -> None:
        """Mark a device reset as starting.

        Clears all cached register values and pushes that immediately to
        entities (instead of waiting for the next poll cycle to discover
        the device is unresponsive) and starts a cooldown window during
        which _async_update_data won't attempt any hardware read at all.
        Without this, a poll can land after a fast reboot has already
        completed and never notice anything happened, silently leaving
        stale pre-reset values on screen the whole time.
        """
        self._reset_in_progress = True
        self._reset_started_at = time.monotonic()
        self.registers = {}
        self.hass.states.async_set(
            "binary_sensor.jaf_reset_in_progress",
            "on",
            {
                "friendly_name": "Reset in progress",
                # wall-clock epoch seconds + duration, so the card (or
                # anything else) can compute a self-correcting countdown
                # instead of trusting its own local timer to stay in sync.
                "started_at": time.time(),
                "cooldown_seconds": RESET_COOLDOWN_SECONDS,
            }
        )
        self.async_set_updated_data(self.registers)

    async def _async_update_data(self):
        """Fetch data with robust error handling"""
        async with self._lock:
            if self._reset_in_progress and self._reset_started_at is not None:
                elapsed = time.monotonic() - self._reset_started_at
                if elapsed < RESET_COOLDOWN_SECONDS:
                    _LOGGER.debug(
                        "Reset cooldown active, skipping read (%.1fs left)",
                        RESET_COOLDOWN_SECONDS - elapsed,
                    )
                    return self.registers

            # Snapshot which reset (if any) was in progress when this read
            # started. write_register()/async_begin_reset() can run while
            # this coroutine is suspended awaiting the device (they don't
            # need this lock), so a reset can be requested *during* a read
            # that was already in flight — that read's eventual "success"
            # must not be allowed to clear a newer reset's in-progress state
            # or repopulate registers with data from before the reset.
            reset_marker = self._reset_started_at

            try:
                # Ensure we have a connection once per cycle instead of letting
                # every register retry its own reconnect (which turned a single
                # outage into dozens of "Failed to connect" log lines/second).
                if not await self.async_connect():
                    await self.async_shutdown()
                    raise UpdateFailed("Cannot connect to device")

                self.registers = {}

                try:
                    values = await self._read_all_registers()
                except Exception as e:
                    if self._reset_in_progress:
                        _LOGGER.debug("Device did not respond — possibly resetting.")
                    else:
                        _LOGGER.warning("Failed to read registers: %s", str(e))
                    if not self.client.connected:
                        await self.async_shutdown()
                    for reg in range(self.register_count):
                        self.registers[reg] = None
                    return self.registers

                if self._reset_started_at != reset_marker:
                    # A newer reset was requested while this read was in
                    # flight; discard this now-stale result instead of
                    # clobbering the newer reset's state.
                    _LOGGER.debug("Discarding stale read: a newer reset started mid-cycle.")
                    return self.registers

                self._reset_in_progress = False
                self._reset_started_at = None
                self.hass.states.async_set(
                    "binary_sensor.jaf_reset_in_progress",
                    "off",
                    {"friendly_name": "Reset in progress"}
                )

                for reg, value in enumerate(values):
                    # Apply temperature offset for temperature registers
                    if reg in [0, 1, 2]:  # Temperature registers
                        value -= TEMP_OFFSET
                        if (value == (-1 * TEMP_OFFSET)):
                            _LOGGER.warning(f"Value cannot be set to -TEMP_OFFSET - {value}")
                            continue

                    # Store value with meaningful key
                    key = REGISTER_MAP.get(reg, f"register_{reg}")
                    self.registers[key] = value

                _LOGGER.debug("Current registers: %s", self.registers)
                return self.registers

            except UpdateFailed:
                raise
            except Exception as e:
                await self.async_shutdown()
                _LOGGER.debug(f"Update failed: {str(e)}")
                raise UpdateFailed(f"Update failed: {str(e)}")

    async def write_register(self, register, value):
        """Write to a single register"""
        async with self._lock:
            old_retries = None
            pymodbus_logger = None
            old_pymodbus_level = None
            try:
                if register == REG_POWER_CONTROL and self.version == "v1.0":
                    _LOGGER.warning("Attempted to write to power control on v1.0 device")
                    return False

                if register == REG_RESET and not self.client.connected:
                    _LOGGER.warning("Cannot send reset command: not connected to device")
                    return False

                _LOGGER.debug("Writing to register %d: %s", register, value)

                # REG_RESET makes the device reboot immediately, so it often
                # drops off the line before it can acknowledge the write —
                # there's no point waiting for a response that isn't coming.
                if register == REG_RESET:
                    old_retries = getattr(self.client, 'retries', None)
                    if old_retries is not None:
                        self.client.retries = 0

                    # The device replying with a garbled/truncated frame (or
                    # nothing) here is expected and already handled below —
                    # not a real error. pymodbus logs the raw trace of that
                    # at ERROR level regardless, so silence its logger for
                    # just this one write instead of scaring the user with
                    # it in the HA log on every reset.
                    pymodbus_logger = logging.getLogger("pymodbus.logging")
                    old_pymodbus_level = pymodbus_logger.level
                    pymodbus_logger.setLevel(logging.CRITICAL)

                try:
                    # Use version-appropriate parameter name
                    if pymodbus.__version__.startswith('2'):
                        response = await self.hass.async_add_executor_job(
                            lambda: self.client.write_register(
                                address=register,
                                value=value,
                                unit=self.device_id
                            )
                        )
                    else:
                        response = await self.client.write_register(
                            address=register,
                            value=value,
                            device_id=self.device_id
                        )
                except Exception as e:
                    if register == REG_RESET:
                        # No response — or a garbled/truncated one — is the
                        # expected outcome here: the device cuts communication
                        # mid-stream to reboot. The TCP socket can stay
                        # reported as "connected" even though a partial reply
                        # has desynced pymodbus's transaction tracking, so
                        # force a clean disconnect here rather than leaving
                        # future reads silently stuck on a corrupted
                        # connection until the cooldown ends.
                        _LOGGER.info(
                            "No response to reset command (device is rebooting): %s", str(e)
                        )
                        await self.async_shutdown()
                        return True
                    raise

                if not response.isError():
                    # Update local state immediately
                    if register < (REGISTER_COUNT_V1 if self.version == "v1.0" else REGISTER_COUNT_V2) :
                        self.registers[register] = value
                    return True
                _LOGGER.warning("Write error: %s", response)
                return False
            except Exception as e:
                _LOGGER.error("Write failed: %s", str(e))
                return False
            finally:
                if register == REG_RESET:
                    if old_retries is not None:
                        self.client.retries = old_retries
                    if pymodbus_logger is not None:
                        pymodbus_logger.setLevel(old_pymodbus_level)

    async def async_set_modbus_address(self, new_address: int) -> bool:
        """Change the device's Modbus slave address and keep talking to it.

        The device itself only ever responds to its (new) configured
        address, so after a successful write we must immediately point the
        client at it too, and persist it in the config entry's data so a
        future reload/restart still finds the device.
        """
        success = await self.write_register(REG_MODBUS_ADDRESS, new_address)
        if success:
            self.device_id = new_address
            self.hass.config_entries.async_update_entry(
                self.entry, data={**self.entry.data, "slave_id": new_address}
            )
        return success

    async def async_set_manual_output_gear(self, gear: int) -> bool:
        """Force a fixed output gear, taking over from the device's own
        temperature control (manual mode) until async_resume_temperature_control
        is called."""
        success = await self.write_register(REG_OUTPUT_GEAR, gear)
        if success:
            self.is_manual_mode = True
        return success

    async def async_resume_temperature_control(self) -> bool:
        """Hand output control back to the device's own temperature logic."""
        success = await self.write_register(REG_OUTPUT_GEAR, OUTPUT_GEAR_AUTO)
        if success:
            self.is_manual_mode = False
        return success