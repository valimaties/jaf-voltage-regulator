DOMAIN = "jaf_voltage_regulator"

# Display language for entity/state names, independent of Home Assistant's
# own system language (which normally drives translation_key lookups).
CONF_LANGUAGE = "language"
DEFAULT_LANGUAGE = "auto"  # "auto" = follow Home Assistant's system language
SUPPORTED_LANGUAGES = ["en", "ro"]
LANGUAGE_SELECT_OPTIONS = [
    {"value": "auto", "label": "Auto (system language)"},
    {"value": "en", "label": "English"},
    {"value": "ro", "label": "Română"},
]

DEFAULT_PORT = 502
DEFAULT_SLAVE_ID = 1
DEFAULT_SCAN_INTERVAL = 1  # seconds; safe now that all registers are read in a single Modbus request per cycle
DEFAULT_BAUDRATE = 9600
DEFAULT_STOPBITS = 1
DEFAULT_BYTESIZE = 8
DEFAULT_PARITY = "N"

DEFAULT_TEMP_LOW = 30 # default value of 30°C = 70 - 40 offsetul (range from (0x002A)42 -> (0x008A)138, adica fara offset inseamna range 2 -> 98 )
DEFAULT_TEMP_HIGH = 50 # default value of 50°C = 90 - 40 offsetul -> (range from (0x002B)43 -> (0x008B)139, adica fara offset inseamna range 3 -> 99 )
DEFAULT_OUTPUT_CAL = 10 # default value 10, accepted values: 0, 10, 15, 20 (in hexa: 0x0000, 0x000a, 0x000f, 0x0014)
DEFAULT_OUTPUT_LOW_LIMIT = 55 # procentul de la care pleaca rotatiile ventilatoarelor.

DEFAULT_WORKING_MODE = 0 # direct ( 1 = inverse)
DEFAULT_TEMP_CONTROL_LOGIC = 0 # direct ( 1 = inverse)

# Connection types
CONNECTION_TYPE_TCP = "tcp"
CONNECTION_TYPE_SERIAL = "serial"

# Register addresses
REG_CURRENT_TEMP = 0x0000
REG_TEMP_LOW_LIMIT = 0x0001
REG_TEMP_HIGH_LIMIT = 0x0002
REG_MODBUS_ADDRESS = 0x0003
REG_WORK_MODE = 0x0004
REG_OUTPUT_LOW_LIMIT = 0x0005
REG_TEMP_CONTROL_LOGIC = 0x0006
REG_OUTPUT_CALIBRATION = 0x0007
REG_OUTPUT_GEAR = 0x0008
REG_POWER_CONTROL = 0x0009  # Only on v2.0
REG_RESET = 0x0020 # write only
REG_RESET_VALUE = 0x00AA

# Register map
REGISTER_MAP = {
    0: "current_temp",
    1: "temp_low_limit",
    2: "temp_high_limit",
    3: "modbus_address",
    4: "work_mode",
    5: "output_low_limit",
    6: "temp_control_logic",
    7: "output_calibration",
    8: "output_gear",
    9: "power_control"  # Only for v2.0
}

# Register count by version
REGISTER_COUNT_V1 = 9  # 0x0000 to 0x0008
REGISTER_COUNT_V2 = 10  # 0x0000 to 0x0009

# Constants
TEMP_OFFSET = 40

# Writing this to REG_OUTPUT_GEAR hands control back to the device's own
# temperature logic (per the JAF22014 manual, section 7.3/7.4.4). Any other
# accepted value (0, or 20-80) forces that output gear and disables the
# device's temperature control until this is written again.
OUTPUT_GEAR_AUTO = 0xFFFF

# Work modes
WORK_MODE_SHUTDOWN = 0x0000
WORK_MODE_CONTINUOUS = 0x0001
WORK_MODES = {
    WORK_MODE_SHUTDOWN: "Shutdown",
    WORK_MODE_CONTINUOUS: "Continuous"
}

# Temperature control logic
TEMP_LOGIC_DIRECT = 0x0000
TEMP_LOGIC_INVERSE = 0x0001
TEMP_LOGICS = {
    TEMP_LOGIC_DIRECT: "Direct",
    TEMP_LOGIC_INVERSE: "Inverse"
}

# Power states
POWER_OFF = 0x0000
POWER_ON = 0x0001
POWER_STATES = {
    POWER_OFF: "Off",
    POWER_ON: "On"
}

# Output calibration (register 0x0007 only accepts these four values)
OUTPUT_CALIBRATION_OPTIONS = {0: "0%", 10: "10%", 15: "15%", 20: "20%"}

# Connection settings
MAX_RETRIES = 3
RETRY_DELAY = 1
CONNECTION_TIMEOUT = 3
RECONNECT_DELAY = 5

# Minimum time to treat the device as resetting/unavailable after a reset
# command is sent, regardless of how quickly it actually reboots. Without
# this, a poll cycle can get lucky and land after the device is already
# back up, silently keeping stale pre-reset values on screen instead of
# ever showing the device as unavailable.
RESET_COOLDOWN_SECONDS = 3
