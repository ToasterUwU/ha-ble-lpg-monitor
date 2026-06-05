"""Parser for BLE LPG Gauge advertisements."""

from __future__ import annotations

import logging
import struct
from dataclasses import dataclass

_LOGGER = logging.getLogger(__name__)


@dataclass
class BLELPGData:
    """Data from a BLE LPG Gauge advertisement."""

    name: str | None = None
    level: float | None = None
    battery: int | None = None
    manufacturer: str | None = None


def parse_advertisement(manufacturer_id: int, data: bytes) -> BLELPGData | None:
    """Parse manufacturer specific data."""
    if manufacturer_id == 945:  # Otodata (0x03B1)
        return parse_otodata(data)
    if manufacturer_id == 65535:  # Rotarex (0xFFFF)
        return parse_rotarex(data)
    return None


def parse_otodata(data: bytes) -> BLELPGData | None:
    """Parse Otodata manufacturer data."""
    # Otodata cycles through different advertising packets.
    # Packet 1: "OTOTELE" or "OTODATA" (Level)
    # Packet 2: Serial Number (Battery)
    # Reference: https://github.com/theengs/decoder/discussions/545

    is_otodata = False
    level: float | None = None
    battery: int | None = None

    # Check for OTOTELE/OTODATA packet (Level)
    if (data.startswith(b"OTOTELE") or data.startswith(b"OTODATA")) and len(data) >= 11:
        is_otodata = True
        try:
            level_raw = struct.unpack_from("<H", data, 9)[0]
            # 0xFFFF (65535) means sensor is not attached to the dial
            if level_raw == 0xFFFF:
                _LOGGER.debug("Otodata sensor reported as disconnected (0xFFFF)")
                level = None
            else:
                level = level_raw / 100.0
                _LOGGER.debug("Otodata level parsed: %s%%", level)
        except (struct.error, ValueError):
            _LOGGER.debug(
                "Failed to parse Otodata level from %s packet", data[:7].decode()
            )

    # Check for Serial/Battery packet (Starts with OTO but not OTOTELE/OTODATA)
    elif data.startswith(b"OTO") and len(data) >= 9:
        is_otodata = True
        bcd_val = data[8]
        # Battery is BCD encoded. e.g., 0x84 = 84%
        if (bcd_val >> 4) <= 9 and (bcd_val & 0x0F) <= 9:
            battery = (bcd_val >> 4) * 10 + (bcd_val & 0x0F)
            _LOGGER.debug("Otodata battery parsed: %s%%", battery)
        else:
            # If not BCD, check if it's a simple percentage (some models might differ)
            if 0 <= bcd_val <= 100:
                battery = bcd_val
                _LOGGER.debug("Otodata battery parsed (direct): %s%%", battery)

    if not is_otodata:
        return None

    return BLELPGData(
        manufacturer="Otodata",
        level=min(max(level, 0.0), 100.0) if level is not None else None,
        battery=battery,
    )


def parse_rotarex(data: bytes) -> BLELPGData | None:
    """Parse Rotarex manufacturer data."""
    # Standard structure: [Battery] [Level] ...
    # WAVE/DIMES structure: [Status Prefix] [Level] [Battery] ...
    # Prefix 0xC0 or 0x80 are common status bytes.
    if len(data) < 2:
        return None

    try:
        val0 = data[0]
        val1 = data[1]

        # Status prefix is typically 0xC0 or 0x80. We exclude 0xFF (often "not supported" battery).
        if val0 in (0xC0, 0x80) and len(data) >= 3:
            level_raw = val1
            battery_raw = data[2]
            _LOGGER.debug(
                "Detected Rotarex prefix format (0x%02x): Level=%s, Battery=%s",
                val0,
                level_raw,
                battery_raw,
            )
        else:
            battery_raw = val0
            level_raw = val1
            _LOGGER.debug(
                "Detected standard Rotarex format: Battery=%s, Level=%s",
                battery_raw,
                level_raw,
            )

        # Validate levels (0-100). 255 (0xFF) is often "not supported".
        battery = int(battery_raw) if 0 <= battery_raw <= 100 else None
        level = float(level_raw) if 0 <= level_raw <= 100 else None

        if level is None and battery is None:
            return None

        return BLELPGData(
            manufacturer="Rotarex",
            level=level,
            battery=battery,
        )
    except (IndexError, ValueError, TypeError):
        return None
