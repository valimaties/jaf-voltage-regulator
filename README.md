# JAF Voltage Regulator

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![GitHub release](https://img.shields.io/github/v/release/valimaties/jaf-voltage-regulator?include_prereleases)](https://github.com/valimaties/jaf-voltage-regulator/releases)
[![License: GPLv3](https://img.shields.io/github/license/valimaties/jaf-voltage-regulator)](LICENSE)

<img width="180" alt="JAF22014" src="images/jaf22014.png" />

A Home Assistant custom integration for the **JAF22014** temperature-controlled AC voltage regulator, communicating over **Modbus** (RS485 serial, or TCP via an RS485-to-network converter). Pairs with a companion Lovelace card: [jaf-voltage-regulator-card](https://github.com/valimaties/jaf-voltage-regulator-card).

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
- Companion [Lovelace card](https://github.com/valimaties/jaf-voltage-regulator-card) that auto-arranges to the available space

## Hardware used

- [JAF22014 Voltage Regulator (220VAC)](https://www.aliexpress.com/item/1005005266477421.html)
- [Waveshare RS485 to WiFi/Ethernet Converter](https://www.aliexpress.com/item/1005004438416702.html) — for TCP connections; any RS485 adapter works for serial
- [12V/2A power supply with backup, DIN rail mounting, model DR12024-01B](https://www.a2t.ro/surse-si-alimentatoare/sursa-de-alimentare-12v-2ah-cu-backup-montare-pe-sina-din.html)

## Installation

### HACS (recommended)

1. In Home Assistant, open **HACS**.
2. Click the ⋮ menu (top right) → **Custom repositories**.
3. Add `https://github.com/valimaties/jaf-voltage-regulator`, category **Integration**.
4. Find **JAF Voltage Regulator** in HACS and install it.
5. Restart Home Assistant.

### Manual

Copy `custom_components/jaf_voltage_regulator` into your Home Assistant `config/custom_components/` folder, then restart.

## Adding the device

**Settings → Devices & Services → Add Integration → JAF Voltage Regulator**

1. Select the connection type — TCP (via an RS485-to-network converter) or native RS485 serial.
2. Enter the connection details (host/port, or serial device and parameters).
3. Configure the device parameters (temperature thresholds, output calibration, work mode, etc.) — these can also be changed later from the integration's **Configure** page, or directly from entities on your dashboard.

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

The companion card now lives in its own repository: **[jaf-voltage-regulator-card](https://github.com/valimaties/jaf-voltage-regulator-card)** — see that repo's README for installation (HACS or manual), screenshots, and the full configuration reference. It auto-arranges based on the available screen or parent size.

You can also build a dashboard with plain Home Assistant entities instead, without the custom card.

## v1.0 vs v2.0 firmware

JAF22014 v2.0 firmware adds a one-click on/off register (**Power Control**), not present on v1.0 devices. This integration exposes it automatically when a v2.0 device is selected during setup. It was implemented against the manufacturer's documentation; the author's own unit is v1.0, so this has not been verified on real v2.0 hardware yet.

## License

This project is licensed under the [GNU General Public License v3.0](LICENSE).
