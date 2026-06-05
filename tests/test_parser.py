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
        # data[0]=ignore, data[1]=Battery, data[2]=Level
        # 50 2e 64 64 -> Battery 46 (0x2E), Level 100 (0x64)
        payload = bytes.fromhex("502e6464")
        result = parse_advertisement(65535, payload)

        self.assertIsNotNone(result)
        self.assertEqual(result.manufacturer, "Rotarex")
        self.assertEqual(result.battery, 46)
        self.assertEqual(result.level, 100.0)

    def test_rotarex_wave_parsing(self):
        """Test decoding of Rotarex WAVE (SRG-1-WAVE) payloads."""
        # c1 3b 40 40 -> Battery 59 (0x3B), Level 64 (0x40)
        payload = bytes.fromhex("c13b4040")
        result = parse_advertisement(65535, payload)

        self.assertIsNotNone(result)
        self.assertEqual(result.manufacturer, "Rotarex")
        self.assertEqual(result.battery, 59)
        self.assertEqual(result.level, 64.0)

    def test_rotarex_alt_prefix(self):
        """Test Rotarex with 0x80 prefix."""
        # 80 64 00 -> Battery 100, Level 0
        payload = bytes.fromhex("806400")
        result = parse_advertisement(65535, payload)
        self.assertIsNotNone(result)
        self.assertEqual(result.battery, 100)
        self.assertEqual(result.level, 0.0)

    def test_otodata_alt_prefix(self):
        """Test Otodata with OTODATA prefix."""
        payload = bytes.fromhex("4f544f44415441020010270000")
        result = parse_advertisement(945, payload)
        self.assertIsNotNone(result)
        self.assertEqual(result.level, 100.0)

    def test_unsupported_manufacturer(self):
        """Ensure unknown manufacturers return None."""
        payload = bytes.fromhex("01020304")
        result = parse_advertisement(123, payload)
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
