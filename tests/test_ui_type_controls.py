"""Transport controls follow the gateway's UI type of the selected source."""

import importlib
from pathlib import Path
import sys
from types import ModuleType
import unittest
from unittest.mock import MagicMock

from homeassistant.components.media_player import MediaPlayerEntityFeature

# Load the platform without integration __init__ and its unrelated dependencies.
ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "_mlgw_ui_type_tests"
package = ModuleType(PACKAGE)
package.__path__ = [str(ROOT / "custom_components" / "mlgw")]
sys.modules[PACKAGE] = package
media_player = importlib.import_module(f"{PACKAGE}.media_player")

RANDOM_REPEAT = (
    MediaPlayerEntityFeature.SHUFFLE_SET | MediaPlayerEntityFeature.REPEAT_SET
)
TRANSPORT = (
    MediaPlayerEntityFeature.PLAY
    | MediaPlayerEntityFeature.PAUSE
    | MediaPlayerEntityFeature.STOP
)


def source(name, status_id, select_id, ui_type=None, fmt="F0"):
    info = {
        "name": name,
        "statusID": status_id,
        "selectID": select_id,
        "format": fmt,
        "destination": 1,
        "secondary": 0,
        "link": 0,
        "selectCmds": [{"cmd": select_id, "format": fmt, "unit": 0}],
    }
    if ui_type is not None:
        info["uiType"] = ui_type
    return info


# As published by a gateway (firmware 2.24b), plus two manually configured sources.
SOURCES = [
    source("TV", 0x0B, 0x80, "15.0"),
    source("Apple TV", 0x0B, 0x80, "8.0"),  # the TV input, set to "DVD generic"
    source("CD", 0x8D, 0x92, "4.0"),
    source("N. MUSIC", 0, 0x94, "9.0"),  # this gateway publishes statusID 0 for N.MUSIC
    source("N. RADIO", 0xA1, 0x93, "10.0"),
    source("Tape", 0x79, 0x91, "14.0"),
    source("Blu-ray", 0, 0xCE, "8.13", fmt="F20"),  # BeoRemote One source
    source("PC", 0x97, 0x83, "0.0"),
    source("Manual CD", 0x8D, 0x92),
    source("Manual TV", 0x0B, 0x80),
]


def features(name):
    gateway = MagicMock()
    gateway._use_mllog = False
    gateway._connectedML = False
    gateway.default_source = None
    speaker = media_player.BeoSpeaker(
        1, "Room", 1, "Room", gateway, [s["name"] for s in SOURCES], SOURCES
    )
    speaker._source = name
    return speaker.supported_features


class UiTypeTests(unittest.TestCase):
    def test_ui_types_with_a_transport(self):
        for name in ("Apple TV", "CD", "N. MUSIC", "Tape"):
            with self.subTest(name):
                self.assertEqual(features(name) & TRANSPORT, TRANSPORT)

    def test_shuffle_and_repeat_stay_with_the_status_id(self):
        self.assertEqual(features("CD") & RANDOM_REPEAT, RANDOM_REPEAT)
        for name in ("Apple TV", "Tape"):
            with self.subTest(name):
                self.assertFalse(features(name) & RANDOM_REPEAT)

    def test_ui_types_without_a_transport(self):
        for name in ("TV", "N. RADIO", "PC", "Blu-ray"):
            with self.subTest(name):
                self.assertFalse(features(name) & TRANSPORT)

    def test_sources_without_a_ui_type_are_judged_by_status_id_as_before(self):
        self.assertEqual(features("Manual CD") & TRANSPORT, TRANSPORT)
        self.assertFalse(features("Manual TV") & TRANSPORT)

    def test_odd_ui_type_values(self):
        for value in (None, "", "x", "4", 4, 4.1, "8.13"):
            with self.subTest(value):
                expected = value in ("4", 4, 4.1, "8.13")
                self.assertEqual(
                    media_player.source_has_transport({"format": "F0", "uiType": value}),
                    expected,
                )
        self.assertFalse(media_player.source_has_transport({"format": "F0"}))
        self.assertFalse(media_player.source_has_transport({}))


if __name__ == "__main__":
    unittest.main()
