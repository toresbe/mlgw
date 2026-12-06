"""The media player takes over its last known state after a restart or reload."""

import asyncio
from datetime import timedelta
import importlib
from pathlib import Path
import sys
from types import ModuleType
import unittest
from unittest.mock import AsyncMock, MagicMock

from homeassistant.const import STATE_OFF, STATE_PAUSED, STATE_PLAYING
from homeassistant.core import State
from homeassistant.util import dt as dt_util

# Load the platform without integration __init__ and its unrelated dependencies.
ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "_mlgw_restore_state_tests"
package = ModuleType(PACKAGE)
package.__path__ = [str(ROOT / "custom_components" / "mlgw")]
sys.modules[PACKAGE] = package
media_player = importlib.import_module(f"{PACKAGE}.media_player")


def source(name, status_id, select_id):
    return {
        "name": name,
        "statusID": status_id,
        "selectID": select_id,
        "format": "F0",
        "destination": 1,
        "secondary": 0,
        "link": 0,
        "selectCmds": [{"cmd": select_id, "format": "F0", "unit": 0}],
    }


SOURCES = [source("TV", 0x0B, 0x80), source("CD", 0x8D, 0x92)]
PLAYING_CD = {
    "source": "CD",
    "media_content_type": "music",
    "media_track": 3,
    "media_title": "Track 3",
}


def added(last_state, age=timedelta(seconds=30), on_before=False):
    """A BeoSpeaker added to Home Assistant with the given saved state."""
    gateway = MagicMock()
    gateway._use_mllog = False
    gateway._connectedML = False
    gateway.default_source = None
    speaker = media_player.BeoSpeaker(
        2, "Living room", 1, "Living room", gateway, [s["name"] for s in SOURCES], SOURCES
    )
    speaker.schedule_update_ha_state = MagicMock()
    speaker.async_get_last_state = AsyncMock(return_value=last_state)
    extra = None
    if age is not None:
        extra = media_player.BeoSpeakerSavedAt(dt_util.utcnow() - age)
    speaker.async_get_last_extra_data = AsyncMock(return_value=extra)
    if on_before:
        speaker.set_state(STATE_PLAYING)
        speaker.set_source(0x0B)
    asyncio.run(speaker.async_added_to_hass())
    return speaker


class RestoreStateTests(unittest.TestCase):
    def test_playing_is_restored_with_source_and_media(self):
        speaker = added(State("media_player.x", STATE_PLAYING, PLAYING_CD))
        self.assertEqual(speaker.state, STATE_PLAYING)
        self.assertEqual(speaker.source, "CD")
        self.assertEqual((speaker.media_track, speaker.media_title), (3, "Track 3"))

    def test_paused_is_restored(self):
        speaker = added(State("media_player.x", STATE_PAUSED, PLAYING_CD))
        self.assertEqual(speaker.state, STATE_PAUSED)

    def test_off_stays_off(self):
        speaker = added(State("media_player.x", STATE_OFF, {}))
        self.assertEqual((speaker.state, speaker.source), (STATE_OFF, None))

    def test_nothing_saved(self):
        speaker = added(None, age=None)
        self.assertEqual((speaker.state, speaker.source), (STATE_OFF, None))

    def test_an_old_state_gives_the_source_but_not_on(self):
        for age in (timedelta(hours=8), None):
            with self.subTest(age=age):
                speaker = added(State("media_player.x", STATE_PLAYING, PLAYING_CD), age=age)
                self.assertEqual((speaker.state, speaker.source), (STATE_OFF, "CD"))
                self.assertIsNone(speaker.media_title)

    def test_a_source_that_no_longer_exists_is_not_restored(self):
        speaker = added(State("media_player.x", STATE_PLAYING, {"source": "Join"}))
        self.assertEqual((speaker.state, speaker.source), (STATE_PLAYING, None))

    def test_what_the_bus_said_meanwhile_wins(self):
        speaker = added(State("media_player.x", STATE_PLAYING, PLAYING_CD), on_before=True)
        self.assertEqual((speaker.state, speaker.source), (STATE_PLAYING, "TV"))
        self.assertIsNone(speaker.media_title)

    def test_the_saved_state_is_stamped(self):
        speaker = added(None, age=None)
        stamp = speaker.extra_restore_state_data.as_dict()["saved_at"]
        self.assertLess(dt_util.utcnow() - dt_util.parse_datetime(stamp), timedelta(seconds=5))


if __name__ == "__main__":
    unittest.main()
