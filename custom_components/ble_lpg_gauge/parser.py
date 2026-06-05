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
    # Packet 1: "OTOTELE" (Level)
    # Packet 2: Serial Number (Battery)
    # Reference: https://github.com/theengs/decoder/discussions/545

    level: float | None = None
    battery: int | None = None

    # Check for OTOTELE packet (Level)
    if data.startswith(b"OTOTELE") and len(data) >= 11:
        try:
            level_raw = struct.unpack_from("<H", data, 9)[0]
            level = level_raw / 100.0
            _LOGGER.debug("Otodata level parsed: %s%%", level)
        except (struct.error, ValueError):
            _LOGGER.debug("Failed to parse Otodata level from OTOTELE packet")

    # Check for Serial/Battery packet (Starts with OTO but not OTOTELE)
    elif data.startswith(b"OTO") and len(data) >= 9:
        bcd_val = data[8]
        # Battery is BCD encoded. e.g., 0x84 = 84%
        if (bcd_val >> 4) <= 9 and (bcd_val & 0x0F) <= 9:
            battery = (bcd_val >> 4) * 10 + (bcd_val & 0x0F)
            _LOGGER.debug("Otodata battery parsed: %s%%", battery)
        else:
            _LOGGER.debug("Invalid BCD for Otodata battery: 0x%02x", bcd_val)

    if level is None and battery is None:
        return None

    return BLELPGData(
        manufacturer="Otodata",
        level=min(max(level, 0.0), 100.0) if level is not None else None,
        battery=battery,
    )


def parse_rotarex(data: bytes) -> BLELPGData | None:
    """Parse Rotarex manufacturer data."""
    # Example raw: 07 ff ff ff 14 43 5f 5f
    # 07 is len, ff ff is ID. Data after ID: ff 14 43 5f 5f
    # Research says original index 3 is Battery, 4 is Tank.
    # If data starts at index 3 of original packet:
    # index 0: Battery, index 1: Tank.
    if len(data) < 2:
        return None

    try:
        battery = data[0]
        level = float(data[1])

        # Validate battery (0-100). If 0xFF (255), it's likely invalid.
        valid_battery = battery if 0 <= battery <= 100 else None

        return BLELPGData(
            manufacturer="Rotarex",
            level=min(max(level, 0.0), 100.0),
            battery=valid_battery,
        )
    except (IndexError, ValueError):
        return None
