import asyncio
import json
import logging
import os
import sys
from datetime import datetime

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
)
_LOGGER = logging.getLogger(__name__)

# Output file
DATA_FILE = "tests/captured_data.json"


class DataCollector:
    def __init__(self):
        self.captured_data = []
        # Load existing data if file exists
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, "r") as f:
                    self.captured_data = json.load(f)
                print(f"Loaded {len(self.captured_data)} existing records.")
            except Exception as e:
                print(f"Error loading existing data: {e}")

    def save(self):
        try:
            with open(DATA_FILE, "w") as f:
                json.dump(self.captured_data, f, indent=2)
            print(f"\nSaved {len(self.captured_data)} records to {DATA_FILE}")
        except Exception as e:
            print(f"Error saving data: {e}")

    def callback(self, device: BLEDevice, advertisement_data: AdvertisementData):
        for m_id, m_data in advertisement_data.manufacturer_data.items():
            # Check if it's an Otodata or Rotarex device
            parsed = parse_advertisement(m_id, m_data)

            # Also catch anything that looks like Otodata even if parsing fails
            is_relevant = (
                parsed is not None
                or m_id == 945
                or m_id == 65535
                or b"OTO" in m_data
                or b"OTO" in (device.name or "").encode()
            )

            if is_relevant:
                record = {
                    "timestamp": datetime.now().isoformat(),
                    "address": device.address,
                    "name": device.name,
                    "rssi": advertisement_data.rssi,
                    "manufacturer_id": m_id,
                    "raw_hex": m_data.hex(),
                    "parsed": {
                        "manufacturer": parsed.manufacturer if parsed else None,
                        "level": parsed.level if parsed else None,
                        "battery": parsed.battery if parsed else None,
                    }
                    if parsed
                    else None,
                }

                # Avoid exact duplicates in a short window
                last_record = self.captured_data[-1] if self.captured_data else None
                if (
                    last_record
                    and last_record["raw_hex"] == record["raw_hex"]
                    and last_record["address"] == record["address"]
                ):
                    return

                self.captured_data.append(record)
                print(
                    f"Captured: [{device.address}] {device.name or 'Unknown'} - {m_data.hex()}"
                )


async def main():
    collector = DataCollector()
    print("Searching for relevant BLE packets...")
    print(f"Data will be saved to: {DATA_FILE}")
    print("Press Ctrl+C to stop and save.")

    scanner = BleakScanner(collector.callback)

    try:
        await scanner.start()
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping capture...")
    finally:
        await scanner.stop()
        collector.save()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
