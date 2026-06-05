import json
import os
import sys

# Add the directory to sys.path to allow direct import of the parser
sys.path.append(
    os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "custom_components/ble_lpg_gauge")
    )
)
from const import DEFAULT_FULL_LEVEL
from parser import parse_advertisement

# File paths
DATA_FILE = "tests/captured_data.json"


def simulate():
    if not os.path.exists(DATA_FILE):
        print(f"Error: {DATA_FILE} not found. Run tools/collect_data.py first.")
        return

    try:
        with open(DATA_FILE, "r") as f:
            records = json.load(f)
    except Exception as e:
        print(f"Error reading {DATA_FILE}: {e}")
        return

    print(f"Simulating parser on {len(records)} captured records...")
    print(f"Using Default Full Level: {DEFAULT_FULL_LEVEL}%")
    print("-" * 80)
    print(
        f"{'Timestamp':<25} | {'Address':<17} | {'Batt':<4} | {'Raw':<4} | {'Remapped':<8}"
    )
    print("-" * 80)

    for record in records:
        addr = record["address"]
        m_id = record["manufacturer_id"]
        raw_hex = record["raw_hex"]
        ts = record["timestamp"].split(".")[0].replace("T", " ")

        # Parse freshly from raw_hex
        data_bytes = bytes.fromhex(raw_hex)
        parsed = parse_advertisement(m_id, data_bytes)

        if parsed:
            batt = f"{parsed.battery}%" if parsed.battery is not None else "N/A"
            raw_lvl = f"{parsed.level}%" if parsed.level is not None else "N/A"

            remapped = "N/A"
            if parsed.level is not None:
                remapped_val = round(
                    min(max((parsed.level / DEFAULT_FULL_LEVEL) * 100.0, 0.0), 100.0), 1
                )
                remapped = f"{remapped_val}%"

            print(f"{ts:<25} | {addr:<17} | {batt:<4} | {raw_lvl:<4} | {remapped:<8}")
        else:
            print(f"{ts:<25} | {addr:<17} | FAILED TO PARSE: {raw_hex}")

    print("-" * 80)


if __name__ == "__main__":
    simulate()
