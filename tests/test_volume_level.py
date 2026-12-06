"""Volume and mute as reported in a product's Picture and Sound Status."""

import importlib
from pathlib import Path
import sys
from types import ModuleType
import unittest
from unittest.mock import MagicMock

from homeassistant.components.media_player import MediaPlayerEntityFeature

# Load the platform without integration __init__ and its unrelated dependencies.
ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "_mlgw_volume_level_tests"
package = ModuleType(PACKAGE)
package.__path__ = [str(ROOT / "custom_components" / "mlgw")]
sys.modules[PACKAGE] = package
media_player = importlib.import_module(f"{PACKAGE}.media_player")


def make_speaker(added=True):
    gateway = MagicMock()
    gateway._use_mllog = False
    gateway._connectedML = False
    gateway.default_source = None
    speaker = media_player.BeoSpeaker(2, "Living room", 1, "Living room", gateway, [], [])
    speaker.schedule_update_ha_state = MagicMock()
    speaker.hass = object() if added else None
    return speaker


class VolumeLevelTests(unittest.TestCase):
    def test_unknown_until_reported(self):
        speaker = make_speaker()
        self.assertIsNone(speaker.volume_level)
        self.assertIsNone(speaker.is_volume_muted)

    def test_reported_volume_and_mute(self):
        speaker = make_speaker()
        speaker.set_volume(45, False)
        self.assertEqual(speaker.volume_level, 0.5)
        self.assertIs(speaker.is_volume_muted, False)
        speaker.set_volume(45, True)
        self.assertIs(speaker.is_volume_muted, True)
        self.assertEqual(speaker.schedule_update_ha_state.call_count, 2)

    def test_scale_ends(self):
        speaker = make_speaker()
        for raw, level in ((0, 0.0), (90, 1.0), (120, 1.0)):
            with self.subTest(raw):
                speaker.set_volume(raw, False)
                self.assertEqual(speaker.volume_level, level)

    def test_every_step_survives_the_round_trip(self):
        speaker = make_speaker()
        for raw in range(91):
            speaker.set_volume(raw, False)
            self.assertEqual(round(speaker.volume_level * 90), raw)

    def test_repeated_report_is_not_written_again(self):
        speaker = make_speaker()
        speaker.set_volume(30, False)
        speaker.set_volume(30, False)
        self.assertEqual(speaker.schedule_update_ha_state.call_count, 1)

    def test_report_before_the_entity_is_added(self):
        speaker = make_speaker(added=False)
        speaker.set_volume(30, False)
        self.assertEqual(speaker.volume_level, 30 / 90)
        speaker.schedule_update_ha_state.assert_not_called()

    def test_no_volume_slider_is_promised(self):
        # the gateway can only step the volume
        speaker = make_speaker()
        self.assertFalse(speaker.supported_features & MediaPlayerEntityFeature.VOLUME_SET)
        self.assertTrue(speaker.supported_features & MediaPlayerEntityFeature.VOLUME_STEP)


if __name__ == "__main__":
    unittest.main()
