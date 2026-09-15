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

- [JAF22014 Voltage Regulator (220VAC)](http://www.jzcet.com/product/AC220Vjiaoliudiaoyadiaosuqi/2023/0223/132.html) — the manufacturer's own product page. Only this one is a hard requirement — the two items below can be swapped for alternatives, but this integration only supports the JAF22014 itself (see [v1.0 vs v2.0 firmware](#v10-vs-v20-firmware))
- [Waveshare RS485 to WiFi/Ethernet Converter](https://www.waveshare.com/wiki/RS485_TO_WIFI/ETH) — for TCP connections; any RS485 adapter works for serial
- [12V/2A power supply with backup, DIN rail mounting, model DR12024-01B](https://www.a2t.ro/surse-si-alimentatoare/sursa-de-alimentare-12v-2ah-cu-backup-montare-pe-sina-din.html) — Romania-only link, shown as an example; any equivalent supply works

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

| Platform | Entity | Access | Description | Notes |
|---|---|---|---|---|
| Sensor | Current Temperature | Read | Live reading from the NTC probe. | Range -9–99 °C, ±1 °C accuracy. |
| Sensor + Number | Temperature Low Limit | Read/Write | Lower bound of the temperature-to-output curve. Below it (minus ~2 °C hysteresis), the regulator either cuts output to 0V or holds the minimum output, depending on Work Mode. | 1–99 °C, default 30 °C. Must stay below the High Limit. |
| Sensor + Number | Temperature High Limit | Read/Write | Upper bound of the curve. At/above it, output reaches full input voltage (Direct logic) or the minimum output (Inverse logic). | 1–99 °C, default 50 °C. Must be greater than the Low Limit. |
| Sensor + Number | Output Low Limit | Read/Write | Minimum effective output gear — the starting point of the ramp, and (in Continuous work mode) the floor the output never drops below. | 20–80%, default 55 (≈180V at 220V input). Lower values widen the regulation range; higher values narrow it. |
| Sensor + Select | Output Calibration | Read/Write | Fine-tunes the SCR's AC zero-crossing detection, which load or grid characteristics can throw off enough to cause poor regulation. | Only change it if regulation misbehaves. 0 / 10 / 15 / 20, default 10. |
| Sensor + Select | Work Mode | Read/Write | What happens outside the Low–High band: **Shutdown** cuts output to 0V; **Continuous** instead holds the Output Low Limit, keeping the load powered. | |
| Sensor + Select | Temperature Control Logic | Read/Write | **Direct**: higher temperature → higher output (fan/cooling use). **Inverse**: higher temperature → lower output (heater use). | |
| Sensor + Number | Modbus Address | Read/Write | RS485/Modbus-RTU slave address. | 1–254, default 1. Changing it updates the live connection immediately. |
| Sensor | Output Gear | Read | Live output percentage the regulator is currently applying, whether driven by temperature control or by a manual override. | |
| Number | Manual Output Gear | Write | Forces a fixed output percentage, bypassing temperature control entirely. | Not persisted — a device reset reverts to temperature control. |
| Button | Resume Temperature Control | Write | Cancels a manual override and hands control back to the temperature curve. | |
| Button | Reset | Write | Fully restarts the device. | The device briefly drops off the bus while rebooting. |
| Sensor + Switch | Power Control | Read/Write | One-click power on/off. | v2.0 firmware only. State survives power loss — the device resumes its last on/off state after a restart. |

The Sensor entities give you read-only history/graphing. The matching Number/Select/Switch entities let you change the same values directly from a dashboard, without opening **Configure**.

Full register-level details (Modbus map, wiring, front-panel button behavior) are in the manufacturer's manual: [JAF22014 User Manual v2.00 (PDF)](docs/JAF22014-UserManual-v2.00.pdf).

## Lovelace card

The companion card now lives in its own repository: **[jaf-voltage-regulator-card](https://github.com/valimaties/jaf-voltage-regulator-card)** — see that repo's README for installation (HACS or manual), screenshots, and the full configuration reference. It auto-arranges based on the available screen or parent size.

You can also build a dashboard with plain Home Assistant entities instead, without the custom card.

## v1.0 vs v2.0 firmware

JAF22014 v2.0 firmware adds a one-click on/off register (**Power Control**), not present on v1.0 devices. This integration exposes it automatically when a v2.0 device is selected during setup. It was implemented against the manufacturer's documentation; the author's own unit is v1.0, so this has not been verified on real v2.0 hardware yet.

## License

This project is licensed under the [GNU General Public License v3.0](LICENSE).
