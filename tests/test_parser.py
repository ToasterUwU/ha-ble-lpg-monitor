import os
import sys
import unittest

# Add the directory to sys.path to allow direct import of the parser
sys.path.append(
    os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "custom_components/ble_lpg_gauge")
    )
)
from parser import parse_advertisement


class TestLPGParser(unittest.TestCase):
    def test_otodata_level_parsing(self):
        """Test decoding of Otodata (0x03B1) level payloads."""
        # HA data (no b1 03): 4f 54 4f 54 45 4c 45 02 00 10 27 00 00
        # 0x2710 = 10000 -> 100.0%
        payload = bytes.fromhex("4f544f54454c45020010270000")
        result = parse_advertisement(945, payload)

        self.assertIsNotNone(result)
        self.assertEqual(result.manufacturer, "Otodata")
        self.assertEqual(result.level, 100.0)
        self.assertIsNone(result.battery)

    def test_otodata_battery_parsing(self):
        """Test decoding of Otodata (0x03B1) battery payloads."""
        # Serial packet: OTO3281H (8 bytes) + 84 (BCD)
        # 4f 54 4f 33 32 38 31 48 84
        payload = bytes.fromhex("4f544f333238314884")
        result = parse_advertisement(945, payload)

        self.assertIsNotNone(result)
        self.assertEqual(result.manufacturer, "Otodata")
        self.assertEqual(result.battery, 84)
        self.assertIsNone(result.level)

    def test_otodata_half_full(self):
        """Test Otodata at 50%."""
        # 50% = 5000 = 0x1388 -> 88 13 (Little Endian)
        payload = bytes.fromhex("4f544f54454c45020088130000")
        result = parse_advertisement(945, payload)
        self.assertEqual(result.level, 50.0)

    def test_rotarex_parsing(self):
        """Test decoding of Rotarex (0xFFFF) payloads."""
        # Data after ID: ff 14 43 5f 5f (Battery=ff, Level=14=20%)
        payload = bytes.fromhex("ff14435f5f")
        result = parse_advertisement(65535, payload)

        self.assertIsNotNone(result)
        self.assertEqual(result.manufacturer, "Rotarex")
        self.assertEqual(result.level, 20.0)
        self.assertIsNone(result.battery)

    def test_rotarex_with_battery(self):
        """Test Rotarex with valid battery info."""
        # 50 hex = 80% Battery, 32 hex = 50% Level
        payload = bytes.fromhex("5032435f5f")
        result = parse_advertisement(65535, payload)
        self.assertEqual(result.level, 50.0)
        self.assertEqual(result.battery, 80)

    def test_unsupported_manufacturer(self):
        """Ensure unknown manufacturers return None."""
        payload = bytes.fromhex("01020304")
        result = parse_advertisement(123, payload)
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
