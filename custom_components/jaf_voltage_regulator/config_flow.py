"""Config flow for JAF Voltage Regulator integration."""
from __future__ import annotations

import voluptuous as vol
import logging

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.selector import selector

from .const import (
    CONNECTION_TYPE_TCP,
    CONNECTION_TYPE_SERIAL,
    DEFAULT_BAUDRATE,
    DEFAULT_BYTESIZE,
    DEFAULT_PARITY,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_SLAVE_ID,
    DEFAULT_STOPBITS,
    DOMAIN,
    DEFAULT_OUTPUT_CAL,
    DEFAULT_TEMP_LOW,
    DEFAULT_TEMP_HIGH,
    DEFAULT_OUTPUT_LOW_LIMIT,
    WORK_MODE_CONTINUOUS,
    WORK_MODE_SHUTDOWN,
    TEMP_LOGIC_DIRECT,
    TEMP_LOGIC_INVERSE,
    DEFAULT_WORKING_MODE,
    DEFAULT_TEMP_CONTROL_LOGIC,
    CONF_LANGUAGE,
    DEFAULT_LANGUAGE,
    LANGUAGE_SELECT_OPTIONS,
)

class JAFVoltageRegulatorConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for JAF Voltage Regulator."""
    
    VERSION = 1
    CONNECTION_CLASS = config_entries.CONN_CLASS_LOCAL_POLL
    
    def __init__(self):
        """Initialize the config flow."""
        self.connection_type = None  # Store connection type between steps

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> "JAFVoltageRegulatorOptionsFlow":
        """Get the options flow for this handler."""
        return JAFVoltageRegulatorOptionsFlow(config_entry)
    
    async def async_step_user(self, user_input=None):
        """Handle the initial step."""
        errors = {}
        
        if user_input is not None:
            self.connection_type = user_input["connection_type"]
            return await self.async_step_connection_details()
        
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Required("connection_type", default=CONNECTION_TYPE_TCP): selector({
                    "select": {
                        "options": [
                            {"value": CONNECTION_TYPE_TCP, "label": "TCP"},
                            {"value": CONNECTION_TYPE_SERIAL, "label": "Serial"},
                        ],
                        "mode": "dropdown"
                    }
                }),
            }),
            errors=errors
        )
    
    async def async_step_connection_details(self, user_input=None):
        """Handle connection details step."""
        errors = {}
        
        if user_input is not None:
            # bytesize/stopbits selectors below hand back string values;
            # normalize to the ints the Modbus serial client needs.
            if "bytesize" in user_input:
                user_input["bytesize"] = int(user_input["bytesize"])
            if "stopbits" in user_input:
                user_input["stopbits"] = int(user_input["stopbits"])

            full_config = {
                "connection_type": self.connection_type,
                **user_input
            }
            full_config["version"] = full_config.get("version", "v1.0")

            return self.async_create_entry(
                title=f"JAF Voltage Regulator ({self.connection_type.upper()})",
                data=full_config,
            )

        if self.connection_type == CONNECTION_TYPE_TCP:
            data_schema = vol.Schema({
                vol.Required("host"): str,
                vol.Optional("port", default=DEFAULT_PORT): int,
                vol.Optional("slave_id", default=DEFAULT_SLAVE_ID): int,
                vol.Optional("version", default="v1.0"): selector({
                    "select": {
                        "options": ["v1.0", "v2.0"],
                        "mode": "dropdown"
                    }
                }),
            })
        else:  # Serial
            data_schema = vol.Schema({
                vol.Required("port"): str,
                vol.Optional("baudrate", default=DEFAULT_BAUDRATE): int,
                vol.Optional("bytesize", default=str(DEFAULT_BYTESIZE)): selector({
                    "select": {"options": ["5", "6", "7", "8"], "mode": "dropdown"}
                }),
                vol.Optional("parity", default=DEFAULT_PARITY): selector({
                    "select": {"options": ["N", "E", "O"], "mode": "dropdown"}
                }),
                vol.Optional("stopbits", default=str(DEFAULT_STOPBITS)): selector({
                    "select": {"options": ["1", "2"], "mode": "dropdown"}
                }),
                vol.Optional("slave_id", default=DEFAULT_SLAVE_ID): int,
                vol.Optional("version", default="v1.0"): selector({
                    "select": {"options": ["v1.0", "v2.0"], "mode": "dropdown"}
                }),
            })
        
        return self.async_show_form(
            step_id="connection_details",
            data_schema=data_schema,
            errors=errors
        )

    async def async_step_reconfigure(self, user_input=None):
        """First reconfigure step: let the user re-pick TCP vs Serial."""
        reconfigure_entry = self._get_reconfigure_entry()
        current_type = reconfigure_entry.data.get("connection_type", CONNECTION_TYPE_TCP)

        if user_input is not None:
            self.connection_type = user_input["connection_type"]
            return await self.async_step_reconfigure_details()

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=vol.Schema({
                vol.Required("connection_type", default=current_type): selector({
                    "select": {
                        "options": [
                            {"value": CONNECTION_TYPE_TCP, "label": "TCP"},
                            {"value": CONNECTION_TYPE_SERIAL, "label": "Serial"},
                        ],
                        "mode": "dropdown"
                    }
                }),
            }),
        )

    async def async_step_reconfigure_details(self, user_input=None):
        """Second reconfigure step: edit the connection details of an existing entry."""
        errors = {}
        reconfigure_entry = self._get_reconfigure_entry()
        current = reconfigure_entry.data
        connection_type = self.connection_type

        if user_input is not None:
            # bytesize/stopbits selectors below hand back string values;
            # normalize to the ints the Modbus serial client needs.
            if "bytesize" in user_input:
                user_input["bytesize"] = int(user_input["bytesize"])
            if "stopbits" in user_input:
                user_input["stopbits"] = int(user_input["stopbits"])

            full_config = {
                "connection_type": connection_type,
                **user_input,
            }
            full_config["version"] = full_config.get("version", current.get("version", "v1.0"))
            return self.async_update_reload_and_abort(
                reconfigure_entry,
                data=full_config,
            )

        # Only reuse defaults from the existing entry if the connection type didn't change
        current = current if current.get("connection_type") == connection_type else {}

        if connection_type == CONNECTION_TYPE_TCP:
            data_schema = vol.Schema({
                vol.Required("host", default=current.get("host", "")): str,
                vol.Optional("port", default=current.get("port", DEFAULT_PORT)): int,
                vol.Optional("slave_id", default=current.get("slave_id", DEFAULT_SLAVE_ID)): int,
                vol.Optional("version", default=current.get("version", "v1.0")): selector({
                    "select": {
                        "options": ["v1.0", "v2.0"],
                        "mode": "dropdown"
                    }
                }),
            })
        else:  # Serial
            data_schema = vol.Schema({
                vol.Required("port", default=current.get("port", "")): str,
                vol.Optional("baudrate", default=current.get("baudrate", DEFAULT_BAUDRATE)): int,
                vol.Optional("bytesize", default=str(current.get("bytesize", DEFAULT_BYTESIZE))): selector({
                    "select": {"options": ["5", "6", "7", "8"], "mode": "dropdown"}
                }),
                vol.Optional("parity", default=current.get("parity", DEFAULT_PARITY)): selector({
                    "select": {"options": ["N", "E", "O"], "mode": "dropdown"}
                }),
                vol.Optional("stopbits", default=str(current.get("stopbits", DEFAULT_STOPBITS))): selector({
                    "select": {"options": ["1", "2"], "mode": "dropdown"}
                }),
                vol.Optional("slave_id", default=current.get("slave_id", DEFAULT_SLAVE_ID)): int,
                vol.Optional("version", default=current.get("version", "v1.0")): selector({
                    "select": {"options": ["v1.0", "v2.0"], "mode": "dropdown"}
                }),
            })

        return self.async_show_form(
            step_id="reconfigure_details",
            data_schema=data_schema,
            errors=errors,
        )


class JAFVoltageRegulatorOptionsFlow(config_entries.OptionsFlow):
    """Handle options flow for JAF Voltage Regulator."""
    
    def __init__(self, config_entry: ConfigEntry) -> None:
        """Initialize options flow."""
        self._config_entry = config_entry
        self.data = dict(config_entry.options or {})

    async def async_step_init(self, user_input=None):
        errors = {}

        min_temp_low = 2
        max_temp_low = 98
        min_temp_high = 3
        max_temp_high = 99
        min_output_low_limit = 20
        max_output_low_limt = 80
        allowed_output_calibrations = [0, 10, 15, 20]

        if user_input is not None:
            # The select selectors below hand back string values; normalize
            # to the ints that get written to the device registers.
            if "work_mode" in user_input:
                user_input["work_mode"] = int(user_input["work_mode"])
            if "temp_control_logic" in user_input:
                user_input["temp_control_logic"] = int(user_input["temp_control_logic"])
            if "output_calibration" in user_input:
                user_input["output_calibration"] = int(user_input["output_calibration"])

            # Validation
            temp_low = user_input.get("temp_low_limit", DEFAULT_TEMP_LOW)
            temp_high = user_input.get("temp_high_limit", DEFAULT_TEMP_HIGH)
            output_low_lim = user_input.get("output_low_limit", DEFAULT_OUTPUT_LOW_LIMIT)
            output_cal = user_input.get("output_calibration", DEFAULT_OUTPUT_CAL)

            if not (min_temp_low <= temp_low <= max_temp_low):
                errors["temp_low_limit"] = f"Must be between {min_temp_low} and {max_temp_low}"
            if not (min_temp_high <= temp_high <= max_temp_high):
                errors["temp_high_limit"] = f"Must be between {min_temp_high} and {max_temp_high}"
            if not (min_output_low_limit <= output_low_lim <= max_output_low_limt):
                errors["output_low_limit"] = f"Must be between {min_output_low_limit} and {max_output_low_limt}"
            if output_cal not in allowed_output_calibrations:
                errors["output_calibration"] = f"Must be one of {allowed_output_calibrations}"

            if not errors:
                self.data.update(user_input)
                # Reload here (instead of via a config-entry update listener)
                # so there is a single, HA-supported reload path — combining
                # both is deprecated as of HA 2026.6 and becomes an error in
                # 2026.12.
                self.hass.config_entries.async_schedule_reload(self._config_entry.entry_id)
                return self.async_create_entry(title="", data=self.data)

        # Build schema. Language is listed first (display order only).
        # work_mode/temp_control_logic/output_calibration use selector()
        # like every other dropdown here — plain vol.In(...) does not
        # reliably pre-select the "default" value in the options UI.
        schema = vol.Schema({
            vol.Optional(
                CONF_LANGUAGE,
                default=self.data.get(CONF_LANGUAGE, DEFAULT_LANGUAGE)
            ): selector({
                "select": {
                    "options": LANGUAGE_SELECT_OPTIONS,
                    "mode": "dropdown"
                }
            }),
            vol.Required(
                "scan_interval",
                default=self.data.get("scan_interval", DEFAULT_SCAN_INTERVAL)
            ): vol.All(vol.Coerce(int), vol.Range(min=1, max=3600)),
            vol.Required(
                "temp_low_limit",
                default=self.data.get("temp_low_limit", DEFAULT_TEMP_LOW)
            ): vol.All(vol.Coerce(int), vol.Range(min=min_temp_low, max=max_temp_low)),
            vol.Required(
                "temp_high_limit",
                default=self.data.get("temp_high_limit", DEFAULT_TEMP_HIGH)
            ): vol.All(vol.Coerce(int), vol.Range(min=min_temp_high, max=max_temp_high)),
            vol.Required(
                "output_low_limit",
                default=self.data.get("output_low_limit", DEFAULT_OUTPUT_LOW_LIMIT)
            ): vol.All(vol.Coerce(int), vol.Range(min=min_output_low_limit, max=max_output_low_limt)),
            vol.Required(
                "output_calibration",
                default=str(self.data.get("output_calibration", DEFAULT_OUTPUT_CAL))
            ): selector({
                "select": {
                    "options": [str(v) for v in allowed_output_calibrations],
                    "mode": "dropdown"
                }
            }),
            vol.Optional(
                "work_mode",
                default=str(self.data.get("work_mode", DEFAULT_WORKING_MODE))
            ): selector({
                "select": {
                    "options": [
                        {"value": str(WORK_MODE_SHUTDOWN), "label": "Shutdown"},
                        {"value": str(WORK_MODE_CONTINUOUS), "label": "Continuous"},
                    ],
                    "mode": "dropdown"
                }
            }),
            vol.Optional(
                "temp_control_logic",
                default=str(self.data.get("temp_control_logic", DEFAULT_TEMP_CONTROL_LOGIC))
            ): selector({
                "select": {
                    "options": [
                        {"value": str(TEMP_LOGIC_DIRECT), "label": "Direct"},
                        {"value": str(TEMP_LOGIC_INVERSE), "label": "Inverse"},
                    ],
                    "mode": "dropdown"
                }
            }),
        })

        return self.async_show_form(
            step_id="init",
            data_schema=schema,
            errors=errors,
        )