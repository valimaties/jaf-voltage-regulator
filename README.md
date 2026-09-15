# JAF Voltage Regulator

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![GitHub release](https://img.shields.io/github/v/release/valimaties/hass-jaf-voltage-regulator?include_prereleases)](https://github.com/valimaties/hass-jaf-voltage-regulator/releases)
[![License: GPLv3](https://img.shields.io/github/license/valimaties/hass-jaf-voltage-regulator)](LICENSE)

<img width="180" alt="JAF22014" src="www/community/jaf-voltage-regulator-card/images/jaf22014.png" />

A Home Assistant custom integration for the **JAF22014** temperature-controlled AC voltage regulator, communicating over **Modbus** (RS485 serial, or TCP via an RS485-to-network converter). Includes a matching custom Lovelace card.

## Table of contents

- [Features](#features)
- [Hardware used](#hardware-used)
- [Installation](#installation)
- [Adding the device](#adding-the-device)
- [Entities](#entities)
- [Lovelace card](#lovelace-card)
- [v1.0 vs v2.0 firmware](#v10-vs-v20-firmware)
- [License](#license)

## Features

- TCP or native RS485 serial connection
- Full read/write control from Home Assistant: temperature thresholds, output calibration, work mode, temperature control logic, manual output override, Modbus address
- Configurable entity display language (English / Romanian / follows Home Assistant's system language)
- Companion Lovelace card that auto-arranges to the available space

## Hardware used

- [JAF22014 Voltage Regulator (220VAC)](https://www.aliexpress.com/item/1005005266477421.html)
- [Waveshare RS485 to WiFi/Ethernet Converter](https://www.aliexpress.com/item/1005004438416702.html) — for TCP connections; any RS485 adapter works for serial
- [12V/2A power supply with backup, DIN rail mounting, model DR12024-01B](https://www.a2t.ro/surse-si-alimentatoare/sursa-de-alimentare-12v-2ah-cu-backup-montare-pe-sina-din.html)

My setup, mounted next to a Huawei inverter:

<img width="1581" height="757" alt="JAF22014 mounted next to a Huawei inverter" src="https://github.com/user-attachments/assets/ef8660ee-b6dc-4016-a446-06effe4b6b00" />

This is a little demo with this integration.
Note: the controls are HA entities, Gauge Card Pro, and custom animated fan button-card.

## Installation

### HACS (recommended)

1. In Home Assistant, open **HACS**.
2. Click the ⋮ menu (top right) → **Custom repositories**.
3. Add `https://github.com/valimaties/hass-jaf-voltage-regulator`, category **Integration**.
4. Find **JAF Voltage Regulator** in HACS and install it.
5. Restart Home Assistant.

### Manual

Copy `custom_components/jaf_voltage_regulator` into your Home Assistant `config/custom_components/` folder, then restart.

## Adding the device

**Settings → Devices & Services → Add Integration → JAF Voltage Regulator**

![Add integration](https://github.com/user-attachments/assets/bad9c905-1f32-4c14-a8a4-38fcc87e6830)

Select the connection type:

![Select connection type](https://github.com/user-attachments/assets/d4cb973c-d5e4-4380-bdd4-c618715ea558)

Enter the connection details:

![Connection details](https://github.com/user-attachments/assets/d80c6c9c-9837-4f8f-a9a5-7e6ba607c863)

Configure the device parameters — these can also be changed later from the integration's **Configure** page, or directly from entities on your dashboard:

<img width="498" height="385" alt="Configure parameters" src="https://github.com/user-attachments/assets/6f584005-7bc8-421d-adc0-46b947c96ab6" />

![Configure parameters 2](https://github.com/user-attachments/assets/ef43a1e2-fcf7-474c-8b7f-9e3af4336ec9)

<img width="658" height="755" alt="Options" src="https://github.com/user-attachments/assets/78f6dbb3-238e-43ca-94ad-d6e7ac44f489" />

## Entities

| Platform | Entity | Access | Notes |
|---|---|---|---|
| Sensor | Current Temperature | Read | |
| Sensor + Number | Temperature Low Limit | Read/Write | |
| Sensor + Number | Temperature High Limit | Read/Write | |
| Sensor + Number | Output Low Limit | Read/Write | Minimum output gear (%) |
| Sensor + Select | Output Calibration | Read/Write | 0 / 10 / 15 / 20 |
| Sensor + Select | Work Mode | Read/Write | Shutdown / Continuous |
| Sensor + Select | Temperature Control Logic | Read/Write | Direct / Inverse |
| Sensor + Number | Modbus Address | Read/Write | Changing it updates the live connection |
| Sensor | Output Gear | Read | Live output percentage |
| Number | Manual Output Gear | Write | Forces a fixed output, overriding temperature control |
| Button | Resume Temperature Control | Write | Exits manual override |
| Button | Reset | Write | Restarts the device |
| Sensor + Switch | Power Control | Read/Write | v2.0 firmware only |

The Sensor entities give you read-only history/graphing. The matching Number/Select/Switch entities let you change the same values directly from a dashboard, without opening **Configure**.

## Lovelace card

This repo includes `jaf-voltage-regulator-card`, a custom card that auto-arranges based on the available screen or parent size:

![Autosize demo](https://github.com/user-attachments/assets/84008d6b-c58a-4dd9-915a-31084b81f384)

Install it via HACS (category **Plugin**), or copy `www/community/jaf-voltage-regulator-card/` into your `config/www/community/` folder and add it as a Lovelace resource.

Example card configuration:

```yaml
type: custom:jaf-voltage-regulator-card
entity: sensor.jaf22014_voltage_regulator_current_temperature
output_low_limit: sensor.jaf22014_voltage_regulator_output_low_limit
temp_low_limit: sensor.jaf22014_voltage_regulator_temperature_low_limit
temp_high_limit: sensor.jaf22014_voltage_regulator_temperature_high_limit
output_gear: sensor.jaf22014_voltage_regulator_output_gear
output_calibration: sensor.jaf22014_voltage_regulator_output_calibration
temp_control_logic: sensor.jaf22014_voltage_regulator_temperature_control_logic
work_mode: sensor.jaf22014_voltage_regulator_work_mode
```

You can also build a dashboard with plain Home Assistant entities instead — this was the initial dashboard, using HA's base controls:

![Base HA controls demo](https://github.com/user-attachments/assets/f6a6fd4e-9889-4fc0-8f23-666b673074ab)

## v1.0 vs v2.0 firmware

JAF22014 v2.0 firmware adds a one-click on/off register (**Power Control**), not present on v1.0 devices. This integration exposes it automatically when a v2.0 device is selected during setup. It was implemented against the manufacturer's documentation; the author's own unit is v1.0, so this has not been verified on real v2.0 hardware yet.

## License

This project is licensed under the [GNU General Public License v3.0](LICENSE).
