"""Sources that the gateway publishes with a sequence of select commands."""

import importlib
from pathlib import Path
import sys
from types import ModuleType
import unittest
from unittest.mock import MagicMock, call, patch

# Load the platform without integration __init__ and its unrelated dependencies.
ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "_mlgw_select_sequence_tests"
package = ModuleType(PACKAGE)
package.__path__ = [str(ROOT / "custom_components" / "mlgw")]
sys.modules[PACKAGE] = package
media_player = importlib.import_module(f"{PACKAGE}.media_player")

N_MUSIC, N_RADIO = 0x7A, 0xA1
MLN = 5

# As published in mlgwpservices.json by a gateway on firmware 2.24b. "PHONO" is the source the
# gateway's Programming > Sources page offers as "N.MUSIC A.AUX" (148+4).
SOURCES = [
    {
        "destination": 1, "format": "F0", "link": 0, "name": "N. RADIO", "secondary": 0,
        "selectCmds": [{"cmd": 147, "format": "F0", "unit": 0}],
        "selectID": 147, "statusID": 161, "uiType": "10.0",
    },
    {
        "destination": 1, "format": "F0", "link": 0, "name": "N. MUSIC", "secondary": 0,
        "selectCmds": [{"cmd": 148, "format": "F0", "unit": 0}],
        "selectID": 148, "statusID": 0, "uiType": "9.0",
    },
    {
        "destination": 1, "format": "F0", "link": 0, "name": "PHONO", "secondary": 0,
        "selectCmds": [{"cmd": 148, "format": "F0", "unit": 0}, {"cmd": 4, "format": "F0", "unit": 0}],
        "selectID": 148, "selectSEQ": [148, 4], "statusID": 0, "uiType": "0.0",
    },
]  # fmt: skip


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
        MLN, "Office", 2, "Office", gateway, [s["name"] for s in SOURCES], SOURCES
    )
    speaker.schedule_update_ha_state = MagicMock()
    speaker.set_ml("0x4")
    return speaker, listeners[0], gateway


def goto_source(source_id):
    event = MagicMock()
    event.data = {
        "from_device": "0x4",
        "to_device": "AUDIO_MASTER",
        "payload_type": "GOTO_SOURCE",
        "payload": {"source": "?", "sourceID": source_id, "channel_track": 0},
    }
    return event


class SelectSequenceTests(unittest.TestCase):
    def setUp(self):
        self.clock = 1000.0
        sleeper = patch("time.sleep", side_effect=self.sleep)
        timer = patch("time.monotonic", side_effect=lambda: self.clock)
        self.sleep_mock = sleeper.start()
        timer.start()
        self.addCleanup(sleeper.stop)
        self.addCleanup(timer.stop)

    def sleep(self, seconds):
        self.clock += seconds

    def test_all_commands_of_a_sequence_are_sent_in_order(self):
        speaker, _, gateway = make_speaker()
        speaker.select_source("PHONO")
        self.assertEqual(
            gateway.mock_calls,
            [
                call.mlgw_send_beo4_select_source(MLN, 1, 148, 0, 0),
                call.mlgw_send_beo4_cmd(MLN, 1, 4, 0, 0),
            ],
        )
        self.sleep_mock.assert_called_once_with(0.3)

    def test_a_single_command_source_is_sent_as_before(self):
        speaker, _, gateway = make_speaker()
        speaker.select_source("N. MUSIC")
        self.assertEqual(
            gateway.mock_calls, [call.mlgw_send_beo4_select_source(MLN, 1, 148, 0, 0)]
        )
        self.sleep_mock.assert_not_called()

    def test_the_products_reaction_keeps_the_sequence_source_selected(self):
        speaker, listener, _ = make_speaker()
        speaker.select_source("PHONO")
        self.clock += 1
        listener(goto_source(N_MUSIC))  # the product asks its master for N.MUSIC
        self.assertEqual(speaker.source, "PHONO")

    def test_status_reports_keep_the_sequence_source_selected(self):
        speaker, _, _ = make_speaker()
        speaker.select_source("PHONO")
        self.clock += 3600
        speaker.set_source(N_MUSIC)
        self.assertEqual(speaker.source, "PHONO")

    def test_a_later_request_at_the_product_selects_the_plain_source(self):
        speaker, listener, _ = make_speaker()
        speaker.select_source("PHONO")
        self.clock += 60
        listener(goto_source(N_MUSIC))  # N.MUSIC pressed on the remote
        self.assertEqual(speaker.source, "N. MUSIC")

    def test_sources_sharing_a_bus_source_other_than_by_sequence(self):
        # e.g. "TV" and a set-top box both on the TV input: whichever was selected stays
        speaker, _, _ = make_speaker()
        speaker._sources.append({**SOURCES[0], "name": "DAB"})
        speaker._source_names.append("DAB")
        speaker.select_source("DAB")
        speaker.set_source(N_RADIO)
        self.assertEqual(speaker.source, "DAB")

    def test_another_bus_source_still_switches(self):
        speaker, _, _ = make_speaker()
        speaker.select_source("PHONO")
        speaker.set_source(N_RADIO)
        self.assertEqual(speaker.source, "N. RADIO")

    def test_first_report_selects_the_plain_source(self):
        speaker, _, _ = make_speaker()
        speaker.set_source(N_MUSIC)
        self.assertEqual(speaker.source, "N. MUSIC")


if __name__ == "__main__":
    unittest.main()
