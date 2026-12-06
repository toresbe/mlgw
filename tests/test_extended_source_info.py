"""Extended source information (artist, album, title, station) on the media player.

The telegram contents are from captures of a BeoMaster 5 running B&O's own software,
once as the audio master and once as a source centre behind a Beosound 3000.
"""

import importlib
from pathlib import Path
import sys
from types import ModuleType
import unittest
from unittest.mock import MagicMock

from homeassistant.const import STATE_PLAYING

# Load the platform without integration __init__ and its unrelated dependencies.
ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "_mlgw_extended_info_tests"
package = ModuleType(PACKAGE)
package.__path__ = [str(ROOT / "custom_components" / "mlgw")]
sys.modules[PACKAGE] = package
media_player = importlib.import_module(f"{PACKAGE}.media_player")
gateway_module = importlib.import_module(f"{PACKAGE}.gateway")

AUDIO_MASTER, SOURCE_CENTER, ALL_LINK = 0xC1, 0xC2, 0x83
CD, RADIO, N_MUSIC, N_RADIO = 0x8D, 0x6F, 0x7A, 0xA1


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


SOURCES = [
    source("CD", CD, 0x92),
    source("RADIO", RADIO, 0x81),
    source("N. MUSIC", 0, 0x94),  # as published by a gateway: no status ID
    source("N. RADIO", N_RADIO, 0x93),
]


def make_speaker():
    """A BeoSpeaker on ML node 0x4 and the listener it registered."""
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
    speaker.set_ml("0x4")
    return speaker, listeners[0]


def event(raw):
    """A telegram as the gateway module decodes and fires it."""
    _event = MagicMock()
    _event.data = gateway_module.decode_ml_to_dict(bytes(raw))
    return _event


def display_source(sender, bus_source, text):
    payload = [0x03, 0x01, 0x01, 0x00, 0x00, *text.ljust(12).encode("latin-1")]
    return event([ALL_LINK, sender, 0x01, 0x2C, 0x00, bus_source, 0x00, 0x06, len(payload), 0x00, *payload])


def extended_info(sender, bus_source, content, info_type, text):
    payload = [info_type, 0x00, 0x01, 0x01, content, 0x05, 0, 0, 0, 0xFF, 0x00, 0xFF, 0x00, 0x01]
    payload += text if isinstance(text, bytes) else text.encode("latin-1")
    return event([ALL_LINK, sender, 0x01, 0x2C, 0x00, bus_source, 0x00, 0x0B, len(payload), 0x00, *payload])


def announce(listener, sender, bus_source, content, label, fields):
    listener(display_source(sender, bus_source, label))
    for info_type, text in fields:
        listener(extended_info(sender, bus_source, content, info_type, text))


def media(speaker):
    return (speaker.media_title, speaker.media_artist, speaker.media_album_name)


UGRESS = [(1, "Electronic"), (2, "Reminiscience"), (3, "Ugress"), (4, "Cthulhu's Night Out"), (5, "NONE"), (6, "Unknown")]
UNTAGGED = [(1, "Unknown Genre"), (2, "Unknown Album"), (3, "Unknown Artist"), (4, "Sunflower"), (5, "NONE"), (6, "Unknown")]
BBC = [(1, b"M\n\r\xcc\xdf\x12\x00 \xe9\x90|"), (2, "News"), (3, "United Kingdom"), (4, "BBC World Service"), (5, "NONE"), (6, "Unknown")]
NRK = [(1, b"M\n\r\xcc\xdf\x12\x00 \xe9\x90|"), (2, "News"), (3, "Norway"), (4, "NRK Alltid Nyheter"), (5, "NONE"), (6, "Unknown")]


class ExtendedSourceInfoTests(unittest.TestCase):
    def listening_to(self, bus_source):
        speaker, listener = make_speaker()
        speaker.set_state(STATE_PLAYING)
        speaker.set_source(bus_source)
        speaker.schedule_update_ha_state.reset_mock()
        return speaker, listener

    def test_decoder_reports_the_content_source(self):
        data = extended_info(AUDIO_MASTER, CD, N_MUSIC, 3, "Ugress").data
        self.assertEqual(data["orig_src"], "CD")
        self.assertEqual(data["payload"]["source"], "N.MUSIC")
        self.assertEqual(data["payload"]["sourceID"], N_MUSIC)
        self.assertEqual(data["payload"]["info_value"], "Ugress")

    def test_n_music_from_a_source_centre(self):
        speaker, listener = self.listening_to(N_MUSIC)
        announce(listener, SOURCE_CENTER, N_MUSIC, N_MUSIC, "N.MUSIC", UGRESS)
        self.assertEqual(media(speaker), ("Cthulhu's Night Out", "Ugress", "Reminiscience"))
        self.assertTrue(speaker.schedule_update_ha_state.called)

    def test_n_music_announced_as_cd_by_a_beomaster_5_audio_master(self):
        speaker, listener = self.listening_to(CD)
        announce(listener, AUDIO_MASTER, CD, N_MUSIC, "CD", UGRESS)
        self.assertEqual(media(speaker), ("Cthulhu's Night Out", "Ugress", "Reminiscience"))

    def test_n_radio_announced_as_radio_by_a_beomaster_5_audio_master(self):
        speaker, listener = self.listening_to(RADIO)
        announce(listener, AUDIO_MASTER, RADIO, N_RADIO, "RADIO", BBC)
        self.assertEqual(media(speaker), ("BBC World Service", "News / United Kingdom", None))

    def test_retune_replaces_the_country(self):
        speaker, listener = self.listening_to(N_RADIO)
        announce(listener, SOURCE_CENTER, N_RADIO, N_RADIO, "N.RADIO", BBC)
        announce(listener, SOURCE_CENTER, N_RADIO, N_RADIO, "N.RADIO", NRK)
        self.assertEqual(media(speaker), ("NRK Alltid Nyheter", "News / Norway", None))

    def test_country_without_genre_does_not_raise(self):
        speaker, listener = self.listening_to(N_RADIO)
        listener(extended_info(SOURCE_CENTER, N_RADIO, N_RADIO, 3, "Norway"))
        self.assertEqual(speaker.media_artist, "Norway")

    def test_placeholders_for_empty_fields_are_dropped(self):
        speaker, listener = self.listening_to(N_MUSIC)
        announce(listener, SOURCE_CENTER, N_MUSIC, N_MUSIC, "N.MUSIC", UGRESS)
        announce(listener, SOURCE_CENTER, N_MUSIC, N_MUSIC, "N.MUSIC", UNTAGGED)
        self.assertEqual(media(speaker), ("Sunflower", None, None))

    def test_titles_that_merely_start_like_a_placeholder_are_kept(self):
        speaker, listener = self.listening_to(N_MUSIC)
        fields = [(2, "Unknown Pleasures"), (3, "Unknown Mortal Orchestra"), (4, "None")]
        announce(listener, SOURCE_CENTER, N_MUSIC, N_MUSIC, "N.MUSIC", fields)
        self.assertEqual(media(speaker), ("None", "Unknown Mortal Orchestra", "Unknown Pleasures"))

    def test_repeated_status_does_not_wipe_the_metadata(self):
        speaker, listener = self.listening_to(CD)
        speaker.set_source_info(CD, 5)
        announce(listener, AUDIO_MASTER, CD, N_MUSIC, "CD", UGRESS)
        for _ in range(3):
            speaker.set_source_info(CD, 5)
        self.assertEqual(media(speaker), ("Cthulhu's Night Out", "Ugress", "Reminiscience"))
        self.assertEqual(speaker.media_track, 5)

    def test_a_new_cd_track_resets_the_title(self):
        speaker, _ = self.listening_to(CD)
        speaker.set_source_info(CD, 3)
        self.assertEqual((speaker.media_track, speaker.media_title), (3, "Track 3"))
        speaker.set_source_info(CD, 4)
        self.assertEqual((speaker.media_track, speaker.media_title), (4, "Track 4"))

    def test_switching_source_drops_the_radio_channel(self):
        speaker, _ = self.listening_to(RADIO)
        speaker.set_source_info(RADIO, 3)
        self.assertEqual(speaker.media_channel, 3)
        speaker.set_source(CD)
        speaker.set_source_info(CD, 0)
        self.assertEqual((speaker.media_channel, speaker.media_title), (None, None))

    def test_a_track_without_title_does_not_keep_the_previous_title(self):
        speaker, listener = self.listening_to(N_MUSIC)
        announce(listener, SOURCE_CENTER, N_MUSIC, N_MUSIC, "N.MUSIC", UGRESS)
        fields = [(2, "Resound"), (3, "Other"), (4, "")]
        announce(listener, SOURCE_CENTER, N_MUSIC, N_MUSIC, "N.MUSIC", fields)
        self.assertEqual(media(speaker), (None, "Other", "Resound"))

    def test_an_announcement_without_station_keeps_the_channel_name(self):
        speaker, listener = self.listening_to(RADIO)
        speaker.set_source_info(RADIO, 3)
        title = speaker.media_title
        self.assertIsNotNone(title)
        announce(listener, AUDIO_MASTER, RADIO, N_RADIO, "RADIO", [(2, "News"), (4, "")])
        self.assertEqual((speaker.media_title, speaker.media_artist), (title, "News"))

    def test_other_listeners_are_left_alone(self):
        for case, bus_source, is_on in (
            ("another source", CD, True),
            ("switched off", N_MUSIC, False),
        ):
            with self.subTest(case):
                speaker, listener = self.listening_to(bus_source)
                if not is_on:
                    speaker._pwon = False
                speaker.schedule_update_ha_state.reset_mock()
                announce(listener, SOURCE_CENTER, N_MUSIC, N_MUSIC, "N.MUSIC", UGRESS)
                self.assertEqual(media(speaker)[1:], (None, None))
                self.assertFalse(speaker.schedule_update_ha_state.called)

    def test_unknown_source_is_ignored(self):
        speaker, listener = self.listening_to(N_MUSIC)
        listener(extended_info(SOURCE_CENTER, 0x8E, 0x8E, 4, "x"))
        self.assertIsNone(speaker.media_title)


if __name__ == "__main__":
    unittest.main()
