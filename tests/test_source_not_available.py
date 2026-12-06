"""A master refusing a source request: the device that asked does not switch on."""

import importlib
from pathlib import Path
import sys
import time
from types import ModuleType
import unittest
from unittest.mock import MagicMock, patch

from homeassistant.const import STATE_OFF, STATE_PLAYING

# Load the platform without integration __init__ and its unrelated dependencies.
ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "_mlgw_source_not_available_tests"
package = ModuleType(PACKAGE)
package.__path__ = [str(ROOT / "custom_components" / "mlgw")]
sys.modules[PACKAGE] = package
media_player = importlib.import_module(f"{PACKAGE}.media_player")
gateway_module = importlib.import_module(f"{PACKAGE}.gateway")

# Captured: a link room (node 04) asks a Beosound 3000 audio master for source 0x8E, which is
# what the Beo4 key "CD2 / Join" requests, and is told that it is not available.
GOTO_8E = "c104010b000000450701028e0002010000"
NOT_AVAILABLE_8E = "04c10114000000440609028e00020020"
# The same room asking for N.MUSIC (0x7A) and being connected.
GOTO_N_MUSIC = "c104010b000000450701027a0002010000"
CURRENT_SOURCE_N_MUSIC = "04c10114000000440b05027a0002010001000000ff"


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


SOURCES = [source("N. MUSIC", 0x7A, 0x94), source("Join", 0, 0x97)]


def make_speaker():
    """A BeoSpeaker on ML node 0x4 and a function that feeds it raw telegrams."""
    gateway = MagicMock()
    gateway._use_mllog = True
    gateway._connectedML = False
    gateway.default_source = None
    listeners = []

    def listen(_event_type, callback):
        listeners.append(callback)
        return lambda: None

    gateway._hass.bus.async_listen = listen
    speaker = media_player.BeoSpeaker(
        3, "Kitchen", 1, "Kitchen", gateway, [s["name"] for s in SOURCES], SOURCES
    )
    speaker.schedule_update_ha_state = MagicMock()
    speaker.hass = object()
    speaker.set_ml("0x4")

    def bus(raw):
        event = MagicMock()
        event.data = gateway_module.decode_ml_to_dict(bytes.fromhex(raw))
        listeners[0](event)

    return speaker, bus


class SourceNotAvailableTests(unittest.TestCase):
    def test_decoder(self):
        data = gateway_module.decode_ml_to_dict(bytes.fromhex(NOT_AVAILABLE_8E))
        self.assertEqual(data["payload_type"], "TRACK_INFO")
        self.assertEqual(data["payload"]["subtype"], "Source Not Available")
        self.assertEqual(data["payload"]["sourceID"], 0x8E)
        current = gateway_module.decode_ml_to_dict(bytes.fromhex(CURRENT_SOURCE_N_MUSIC))
        self.assertEqual(current["payload"]["subtype"], "Current Source")

    def test_refused_request_from_the_remote_leaves_the_device_off(self):
        speaker, bus = make_speaker()
        bus(GOTO_8E)
        self.assertEqual(speaker.state, STATE_PLAYING)
        speaker.schedule_update_ha_state.reset_mock()
        bus(NOT_AVAILABLE_8E)
        self.assertEqual(speaker.state, STATE_OFF)
        self.assertTrue(speaker.schedule_update_ha_state.called)

    def test_refused_selection_from_home_assistant_leaves_the_device_off(self):
        speaker, bus = make_speaker()
        speaker.select_source("Join")
        self.assertEqual(speaker.state, STATE_PLAYING)
        bus(GOTO_8E)  # the device acting on the command
        bus(NOT_AVAILABLE_8E)
        self.assertEqual(speaker.state, STATE_OFF)

    def test_a_device_that_was_playing_is_left_as_it_is(self):
        speaker, bus = make_speaker()
        bus(GOTO_N_MUSIC)
        bus(CURRENT_SOURCE_N_MUSIC)
        speaker.select_source("Join")
        bus(GOTO_8E)
        bus(NOT_AVAILABLE_8E)
        self.assertEqual(speaker.state, STATE_PLAYING)

    def test_an_old_selection_does_not_colour_a_later_request(self):
        speaker, bus = make_speaker()
        speaker.select_source("N. MUSIC")  # from off; no request seen for it
        with patch("time.monotonic", return_value=time.monotonic() + 60):
            bus(GOTO_8E)  # a minute later, from the remote, while playing
            bus(NOT_AVAILABLE_8E)
        self.assertEqual(speaker.state, STATE_PLAYING)

    def test_a_granted_request_is_not_affected(self):
        speaker, bus = make_speaker()
        bus(GOTO_N_MUSIC)
        bus(CURRENT_SOURCE_N_MUSIC)
        self.assertEqual((speaker.state, speaker.source), (STATE_PLAYING, "N. MUSIC"))

    def test_refusal_meant_for_another_device_is_ignored(self):
        speaker, bus = make_speaker()
        bus(GOTO_N_MUSIC)
        bus("03" + NOT_AVAILABLE_8E[2:])  # addressed to node 03
        self.assertEqual(speaker.state, STATE_PLAYING)


if __name__ == "__main__":
    unittest.main()
