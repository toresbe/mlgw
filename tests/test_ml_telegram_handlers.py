"""Each kind of ML telegram reaches its handler, and only when it concerns the speaker."""

import importlib
from pathlib import Path
import sys
from types import ModuleType
import unittest
from unittest.mock import MagicMock

from homeassistant.const import STATE_OFF, STATE_PLAYING

# Load the platform without integration __init__ and its unrelated dependencies.
ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "_mlgw_telegram_handler_tests"
package = ModuleType(PACKAGE)
package.__path__ = [str(ROOT / "custom_components" / "mlgw")]
sys.modules[PACKAGE] = package
media_player = importlib.import_module(f"{PACKAGE}.media_player")


def source(name, status_id, select_id, destination=1):
    return {
        "name": name,
        "statusID": status_id,
        "selectID": select_id,
        "format": "F0",
        "destination": destination,
        "secondary": 0,
        "link": 0,
        "selectCmds": [{"cmd": select_id, "format": "F0"}],
    }


SOURCES = [
    source("CD", 0x8D, 0x92),
    source("RADIO", 0x6F, 0x81),
    source("TV", 0x0B, 0x80, 0),
    source("DVD", 0x29, 0x86, 0),
]


def make_speaker(ml="0x4"):
    """A BeoSpeaker with the given ML address and the listener it registered."""
    gateway = MagicMock()
    gateway._use_mllog = True
    gateway.default_source = None
    listeners = []

    def listen(_event_type, callback):
        listeners.append(callback)
        return lambda: None

    gateway._hass.bus.async_listen = listen
    speaker = media_player.BeoSpeaker(
        4, "Kitchen", 1, "Kitchen", gateway, [s["name"] for s in SOURCES], SOURCES
    )
    speaker.schedule_update_ha_state = MagicMock()
    speaker.hass = object()
    if ml is not None:
        speaker.set_ml(ml)
    return speaker, listeners[0]


def send(listener, from_device, to_device, payload_type, **payload):
    event = MagicMock()
    event.data = {
        "from_device": from_device,
        "to_device": to_device,
        "payload_type": payload_type,
        "orig_src": "CD",
        "payload": payload,
    }
    listener(event)


def status(source_name, source_id, channel_track, local_source=0x00):
    return {
        "source": source_name,
        "sourceID": source_id,
        "channel_track": channel_track,
        "local_source": local_source,
    }


class StatusInfoTests(unittest.TestCase):
    def test_an_audio_master_takes_the_source_and_track_it_reports(self):
        speaker, listener = make_speaker("AUDIO_MASTER")
        send(listener, "AUDIO_MASTER", "ALL", "STATUS_INFO", **status("CD", 0x8D, 3))
        self.assertEqual(speaker.source, "CD")
        self.assertEqual(speaker.media_track, 3)

    def test_a_link_speaker_ignores_its_own_status_sent_to_others(self):
        speaker, listener = make_speaker()
        send(listener, "0x4", "ALL", "STATUS_INFO", **status("CD", 0x8D, 3))
        self.assertIsNone(speaker.source)

    def test_a_status_sent_to_the_gateway_sets_the_source(self):
        speaker, listener = make_speaker()
        send(listener, "0x4", "MLGW", "STATUS_INFO", **status("RADIO", 0x6F, 2))
        self.assertEqual(speaker.source, "RADIO")
        self.assertEqual(speaker.media_channel, 2)

    def test_a_video_master_takes_a_source_with_a_channel(self):
        speaker, listener = make_speaker("VIDEO_MASTER")
        send(listener, "VIDEO_MASTER", "ALL", "STATUS_INFO", **status("TV", 0x0B, 5))
        self.assertEqual(speaker.source, "TV")
        self.assertEqual(speaker.media_channel, 5)

    def test_a_video_master_ignores_a_status_without_a_channel(self):
        speaker, listener = make_speaker("VIDEO_MASTER")
        send(listener, "VIDEO_MASTER", "ALL", "STATUS_INFO", **status("TV", 0x0B, 0))
        self.assertIsNone(speaker.source)

    def test_a_video_master_ignores_a_status_of_a_local_source(self):
        speaker, listener = make_speaker("VIDEO_MASTER")
        send(
            listener, "VIDEO_MASTER", "ALL", "STATUS_INFO", **status("TV", 0x0B, 5, 0x80)
        )
        self.assertIsNone(speaker.source)

    def test_a_dvd_status_sets_the_source_but_not_the_track(self):
        speaker, listener = make_speaker("VIDEO_MASTER")
        send(listener, "VIDEO_MASTER", "ALL", "STATUS_INFO", **status("DVD", 0x29, 4))
        self.assertEqual(speaker.source, "DVD")
        self.assertIsNone(speaker.media_track)

    def test_a_status_from_another_device_is_ignored(self):
        speaker, listener = make_speaker()
        send(listener, "0x9", "MLGW", "STATUS_INFO", **status("CD", 0x8D, 3))
        self.assertIsNone(speaker.source)


class TrackInfoTests(unittest.TestCase):
    def playing(self, source_id, ml="0x4"):
        speaker, listener = make_speaker(ml)
        speaker.set_state(STATE_PLAYING)
        speaker.set_source(source_id)
        return speaker, listener

    def test_video_track_info_sets_the_channel(self):
        speaker, listener = self.playing(0x0B)
        send(
            listener, "0x4", "ALL", "VIDEO_TRACK_INFO", sourceID=0x0B, channel_track=7
        )
        self.assertEqual(speaker.media_channel, 7)

    def test_video_track_info_without_a_channel_is_ignored(self):
        speaker, listener = self.playing(0x0B)
        for channel in (0, 0xFF):
            send(
                listener,
                "0x4",
                "ALL",
                "VIDEO_TRACK_INFO",
                sourceID=0x0B,
                channel_track=channel,
            )
        self.assertIsNone(speaker.media_channel)

    def test_track_info_long_sent_to_me_sets_the_track(self):
        speaker, listener = self.playing(0x8D)
        send(
            listener,
            "AUDIO_MASTER",
            "0x4",
            "TRACK_INFO_LONG",
            sourceID=0x8D,
            channel_track=6,
            activity="Stop",
        )
        self.assertEqual(speaker.media_track, 6)

    def test_track_info_long_without_a_track_counts_only_while_playing(self):
        speaker, listener = self.playing(0x8D)
        speaker._playing = False
        long = {"sourceID": 0x8D, "channel_track": 0}
        send(listener, "AUDIO_MASTER", "0x4", "TRACK_INFO_LONG", **long, activity="Stop")
        self.assertFalse(speaker._playing)
        send(
            listener, "AUDIO_MASTER", "0x4", "TRACK_INFO_LONG", **long, activity="Playing"
        )
        self.assertTrue(speaker._playing)

    def test_track_info_long_sent_to_another_device_is_ignored(self):
        speaker, listener = self.playing(0x8D)
        send(
            listener,
            "AUDIO_MASTER",
            "0x9",
            "TRACK_INFO_LONG",
            sourceID=0x8D,
            channel_track=6,
            activity="Playing",
        )
        self.assertIsNone(speaker.media_track)

    def test_change_source_sent_to_me_changes_the_source(self):
        speaker, listener = self.playing(0x8D)
        speaker.set_source_info(0x8D, 3)
        send(
            listener,
            "AUDIO_MASTER",
            "0x4",
            "TRACK_INFO",
            subtype="Change Source",
            source="RADIO",
            sourceID=0x6F,
        )
        self.assertEqual(speaker.source, "RADIO")
        self.assertIsNone(speaker.media_track)

    def test_other_track_info_changes_nothing(self):
        speaker, listener = self.playing(0x8D)
        send(
            listener,
            "AUDIO_MASTER",
            "0x4",
            "TRACK_INFO",
            subtype="Current Source",
            source="RADIO",
            sourceID=0x6F,
        )
        self.assertEqual(speaker.source, "CD")


class DispatchTests(unittest.TestCase):
    def test_nothing_is_handled_before_the_ml_address_is_known(self):
        speaker, listener = make_speaker(ml=None)
        send(listener, None, "ALL", "GOTO_SOURCE", source="CD", sourceID=0x8D, channel_track=1)
        self.assertEqual(speaker.state, STATE_OFF)

    def test_a_telegram_can_concern_the_speaker_in_more_than_one_way(self):
        # An audio master's own Beo4 key telegram: from me, and to the audio master.
        speaker, listener = make_speaker("AUDIO_MASTER")
        speaker.set_state(STATE_PLAYING)
        speaker.set_source(0x8D)
        send(
            listener, "AUDIO_MASTER", "AUDIO_MASTER", "BEO4_KEY", sourceID=0x8D, command="Stop"
        )
        self.assertFalse(speaker._playing)

    def test_an_unknown_payload_type_is_ignored(self):
        speaker, listener = make_speaker()
        send(listener, "0x4", "0x4", "CLOCK")
        self.assertEqual(speaker.state, STATE_OFF)
        self.assertEqual(speaker.schedule_update_ha_state.call_count, 0)


if __name__ == "__main__":
    unittest.main()
