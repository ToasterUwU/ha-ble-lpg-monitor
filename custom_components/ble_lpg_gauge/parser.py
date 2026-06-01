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
    # Example raw: b1 03 4f 54 4f 54 45 4c 45 02 00 10 27 00 00
    # HA data (no b1 03): 4f 54 4f 54 45 4c 45 02 00 10 27 00 00
    # Level was at 11-12 in raw. Now at 9-10 in HA data.
    if len(data) < 11:
        return None
    
    try:
        level_raw = struct.unpack_from("<H", data, 9)[0]
        level = level_raw / 100.0
        return BLELPGData(
            manufacturer="Otodata",
            level=min(max(level, 0.0), 100.0)
        )
    except (struct.error, ValueError):
        return None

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
            battery=valid_battery
        )
    except (IndexError, ValueError):
        return None
