"""The named source IDs must keep the values the tables were written with."""

import importlib
from pathlib import Path
import sys
from types import ModuleType
import unittest

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "_mlgw_source_constants_tests"
package = ModuleType(PACKAGE)
package.__path__ = [str(ROOT / "custom_components" / "mlgw")]
sys.modules[PACKAGE] = package
const = importlib.import_module(f"{PACKAGE}.const")


class SourceConstantsTests(unittest.TestCase):
    def test_source_table(self):
        self.assertEqual(
            const.ml_selectedsourcedict,
            {
                0x00: "NONE", 0x0B: "TV", 0x15: "V.MEM", 0x16: "DVD2", 0x1F: "DTV",
                0x29: "DVD", 0x33: "V.AUX", 0x3E: "DOORCAM", 0x47: "PC", 0x6F: "RADIO",
                0x79: "A.MEM", 0x7A: "N.MUSIC", 0x8D: "CD", 0x97: "A.AUX", 0xA1: "N.RADIO",
                0xFE: "<ALL>",
            },
        )  # fmt: skip

    def test_source_types(self):
        self.assertEqual(
            const.ml_selectedsource_type_dict,
            {
                "VIDEO": (0x0B, 0x15, 0x16, 0x1F, 0x29, 0x33, 0x3E),
                "VIDEO_PAUSABLE": (0x16, 0x29),
                "AUDIO": (0x6F, 0x79, 0x7A, 0xA1, 0x8D, 0x97, 0x47),
                "AUDIO_PAUSABLE": (0x8D, 0x7A),
            },
        )


if __name__ == "__main__":
    unittest.main()
