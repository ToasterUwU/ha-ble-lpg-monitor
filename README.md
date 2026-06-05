# BLE LPG Gauge for Home Assistant

Home Assistant integration for BLE LPG Gauges (Otodata RC1010 and Rotarex SRG/DIMES).

> [!IMPORTANT]
> **Disclaimer:** This project is a **Proof of Concept** and is predominantly written by **Gemini CLI** (an AI agent) under the oversight and direction of [ToasterUwU](https://github.com/ToasterUwU). This is a **work in progress** and is not intended to be a "serious" project maintained for a broad userbase. The AI-assisted code may be trashed, refactored, or manually remade by the maintainer at any point to ensure maximum reliability, readability, and adherence to Home Assistant standards.

## Features
- Passive BLE scanning (saves battery).
- Automatic discovery.
- Supports Otodata RC1010 (Propane).
- Supports Rotarex SRG/DIMES (LPG).

## Installation
1. Install [HACS](https://hacs.xyz/).
2. Add this repository as a [custom repository](https://hacs.xyz/docs/faq/custom_repositories).
3. Search for "BLE LPG Gauge" and install.
4. Restart Home Assistant.
5. In Home Assistant, go to Settings -> Devices & Services -> Add Integration and search for "BLE LPG Gauge".
