import asyncio
import logging
import os
import sys

from bleak import BleakScanner
from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData

# Add the directory to sys.path to allow direct import of the parser
sys.path.append(
    os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "custom_components/ble_lpg_gauge")
    )
)
from parser import parse_advertisement

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
_LOGGER = logging.getLogger(__name__)


def callback(device: BLEDevice, advertisement_data: AdvertisementData):
    """Scan callback to identify and parse supported LPG gauges."""
    for manufacturer_id, data in advertisement_data.manufacturer_data.items():
        parsed = parse_advertisement(manufacturer_id, data)
        if parsed:
            print("-" * 40)
            print(f"Device Found: {device.name or 'Unknown'} [{device.address}]")
            print(f"Manufacturer: {parsed.manufacturer}")
            print(f"Tank Level:   {parsed.level}%")
            if parsed.battery is not None:
                print(f"Battery:      {parsed.battery}%")
            print(f"RSSI:         {advertisement_data.rssi} dBm")
            print("-" * 40)


async def main():
    """Main loop to scan for BLE advertisements."""
    print("Searching for BLE LPG Gauges (Otodata/Rotarex)...")
    print("Press Ctrl+C to stop.")

    scanner = BleakScanner(callback)

    try:
        await scanner.start()
        # Keep running until interrupted
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping scan...")
    finally:
        await scanner.stop()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
