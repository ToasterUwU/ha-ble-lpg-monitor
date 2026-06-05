import asyncio
import logging
import os
import sys
from dataclasses import dataclass

from bleak import BleakScanner
from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData

# Add the directory to sys.path to allow direct import of the parser
sys.path.append(
    os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "custom_components/ble_lpg_gauge")
    )
)
from const import DEFAULT_FULL_LEVEL
from parser import parse_advertisement

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
_LOGGER = logging.getLogger(__name__)


@dataclass
class DeviceState:
    """State of a discovered device."""

    address: str
    name: str | None = None
    manufacturer: str | None = None
    level: float | None = None
    battery: int | None = None
    rssi: int | None = None
    last_raw: str = ""


# Global state tracking
DEVICES: dict[str, DeviceState] = {}


def callback(device: BLEDevice, advertisement_data: AdvertisementData):
    """Scan callback to identify and parse supported LPG gauges."""
    # Debug: show any manufacturer data for potential Otodata identification
    for m_id, m_data in advertisement_data.manufacturer_data.items():
        if (
            m_id == 945
            or m_id == 65535
            or b"OTO" in m_data
            or b"OTO" in (device.name or "").encode()
        ):
            parsed = parse_advertisement(m_id, m_data)

            state = DEVICES.get(device.address)
            if not state:
                state = DeviceState(address=device.address, name=device.name)
                DEVICES[device.address] = state

            if parsed:
                state.manufacturer = parsed.manufacturer
                if parsed.level is not None:
                    state.level = parsed.level
                if parsed.battery is not None:
                    state.battery = parsed.battery

            state.rssi = advertisement_data.rssi
            state.last_raw = f"ID: {m_id} (0x{m_id:04x}), Data: {m_data.hex()}"

            # Print concise update
            print(
                f"[{device.address}] {state.name or 'Unknown'} | RSSI: {state.rssi}dBm"
            )
            if state.manufacturer:
                print(f"  Manufacturer: {state.manufacturer}")
            if state.level is not None:
                mapped = round(
                    min(max((state.level / DEFAULT_FULL_LEVEL) * 100.0, 0.0), 100.0), 1
                )
                print(
                    f"  Level: {state.level}% -> {mapped}% (Full={DEFAULT_FULL_LEVEL}%)"
                )
            if state.battery is not None:
                print(f"  Battery: {state.battery}%")
            print(f"  Raw: {state.last_raw}")
            print("-" * 20)


async def main():
    """Main loop to scan for BLE advertisements."""
    print("Searching for BLE LPG Gauges (Otodata/Rotarex)...")
    print(f"Using Default Full Level: {DEFAULT_FULL_LEVEL}%")
    print("Press Ctrl+C to stop.")

    scanner = BleakScanner(callback)

    try:
        await scanner.start()
        # Keep running until interrupted
        while True:
            await asyncio.sleep(0.1)
    except KeyboardInterrupt:
        print("\nStopping scan...")
    finally:
        await scanner.stop()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
