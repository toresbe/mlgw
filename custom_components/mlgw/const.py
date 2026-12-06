"""Constants for the MasterLink Gateway integration.

Key references:

http://mlgw.bang-olufsen.dk/source/documents/mlgw_2.24b/
https://tidsskrift.dk/daimipb/article/download/7043/6004/0


Thanks to https://github.com/Lele-72 for discovering a lot of the more arcane commands!




"""

DOMAIN = "mlgw"
MLGW_GATEWAY = "MLGW_GATEWAY"
MLGW_DEVICES = "MLGW_DEVICES"
MLGW_GATEWAY_CONFIGURATION_DATA = "MLGW_GATEWAY_CONFIG_DATA"

# ##### Requests data
BASE_URL = "http://{0}/{1}"
MLGW_CONFIG_JSON_PATH = "mlgwpservices.json"
TIMEOUT = 5.0
ML_ID_TIMEOUT = 5           # the number of seconds we wait to get back all the ML IDs. 

# ########################################################################################
# ##### Events

MLGW_EVENT_ML_TELEGRAM = f"{DOMAIN}.ML_telegram"
MLGW_EVENT_MLGW_TELEGRAM = f"{DOMAIN}.MLGW_telegram"

# ########################################################################################
# ##### Configuration contants


CONF_MLGW_DEFAULT_SOURCE = "default_source"
CONF_MLGW_AVAILABLE_SOURCES = "available_sources"
MLGW_DEFAULT_SOURCE = "A.MEM"
MLGW_AVAILABLE_SOURCES = ["CD", "RADIO", "A.MEM"]

CONF_MLGW_DEVICE_NAME = "name"
CONF_MLGW_DEVICE_MLN = "mln"
CONF_MLGW_DEVICE_ROOM = "room"
CONF_MLGW_DEVICE_MLID = "id"
# this is an undocumented feature of the MasterLink Gateway that provides complete access to the ML data bus,
# so that the integration can listen to all events running on the bus and provide enhanced functionality.
# if you decide to use it, then Username must be 'admin' and password must be the admin password.
CONF_MLGW_USE_MLLOG = "use_mllog"


# ########################################################################################
# ##### Services

ATTR_MLGW_BUTTON = "button"
ATTR_MLGW_ACTION = "action"


# ########################################################################################
# ##### MasterLink (not MLGW)  Protocol packet constants


ml_telegram_type_dict = dict(
    [
        (0x0A, "COMMAND"),
        (0x0B, "REQUEST"),
        (0x14, "RESPONSE"),
        (0x2C, "INFO"),
        (0x5E, "CONFIG"),
    ]
)

ml_command_type_dict = dict(
    [
        (0x04, "MASTER_PRESENT"),
        # DISPLAY_SOURCE: Message sent with a payload showing the displayed source name.
        # subtype 3 has the printable source name starting at byte 10 of the payload
        (0x06, "DISPLAY_SOURCE"),
        # START_VIDEO_DISTRIBUTION: Sent when a locally playing source starts being distributed on coaxial cable
        (0x07, "START_VIDEO_DISTRIBUTION"),
        # REQUEST_DISTRIBUTED_SOURCE: seen when a device asks what source is being distributed
        # subtypes seen 01:request 04:no source 06:has source (byte 13 is source)
        (0x08, "REQUEST_DISTRIBUTED_SOURCE"),
        # EXTENDED_SOURCE_INFORMATION: message with 6 subtypes showing information about the source.
        # Printable info at byte 14 of the payload
        # For Radio: 1: "" 2: Genre 3: Country 4: RDS info 5: Associated beo4 button 6: "Unknown"
        # For A.Mem: 1: Genre 2: Album 3: Artist 4: Track name 5: Associated beo4 button 6: "Unknown"
        (0x0B, "EXTENDED_SOURCE_INFORMATION"),
        # BEO4_KEY fired when a key on the remote control is pressed
        (0x0D, "BEO4_KEY"),
        (0x10, "STANDBY"),  # Fired when device requests to go in standby
        (0x11, "RELEASE"),  # Fired by a device that turns off
        (0x20, "MLGW_REMOTE_BEO4"),
        # REQUEST_LOCAL_SOURCE: Seen when a device asks what source is playing locally to a device
        # subtypes seen 02:request 04:no source 05:secondary source 06:primary source (byte 11 is source)
        # byte 10 is bitmask for distribution: 0x01: coaxial cable - 0x02: MasterLink ML_BUS - 0x08: local screen
        (0x30, "REQUEST_LOCAL_SOURCE"),
        (0x3C, "TIMER"),
        (0x40, "CLOCK"),
        (0x44, "TRACK_INFO"),
        (0x45, "GOTO_SOURCE"), # fired when a device requests a source
        # LOCK_MANAGER_COMMAND: Lock to Determine what device issues source commands
        # reference: https://tidsskrift.dk/daimipb/article/download/7043/6004/0
        (0x5C, "LOCK_MANAGER_COMMAND"),
        (0x6C, "DISTRIBUTION_REQUEST"),
        (0x82, "TRACK_INFO_LONG"),
        # Source Status
        # byte 10:source - byte 13: 80 when DTV is turned off. 00 when it's on
        # byte 18H 17L: source medium - byte 19: channel/track - byte 21:activity
        # byte 22: 01: audio source 02: video source ff:undefined - byte 23: picture identifier
        (0x87, "STATUS_INFO"),
        (0x94, "VIDEO_TRACK_INFO"),
        (0x96, "PC_PRESENT"),
        # PICTURE AND SOUND STATUS
        # byte 0: bit 0-1: sound status - bit 2-3: stereo mode (can be 0 in a 5.1 setup)
        # byte 1: speaker mode (see below)
        # byte 2: audio volume
        # byte 3: picture format identifier (see below)
        # byte 4: bit 0: screen1 mute - bit 1: screen2 mute - bit 2: screen1 active - bit 3: screen2 active - bit 4: cinema mode
        (0x98, "PICT_SOUND_STATUS"),
    ]
)

ml_command_type_request_key_subtype_dict = dict(
    [
        (0x01, "Request Key"),
        (0x02, "Transfer Key"),
        (0x03, "Transfer Impossible"),
        (0x04, "Key Received"),
        (0x05, "Timeout"),
        (0xFF, "Undefined"),
    ]
)

ml_state_dict = dict(
    [
        (0x00, "Unknown"),
        (0x01, "Stop"),
        (0x02, "Playing"),
        (0x03, "Fast Forward"),
        (0x04, "Rewind"),
        (0x05, "Record Lock"),
        (0x06, "Standby"),
        (0x07, "Load / No Media"),
        (0x08, "Still Picture"),
        (0x14, "Scan Forward"),
        (0x15, "Scan Reverse"),
        (0xFF, "Blank Status"),
    ]
)

mlgw_sourceactivitydict = ml_state_dict

ml_pictureformatdict = dict(
    [
        (0x00, "Not known"),
        (0x01, "Known by decoder"),
        (0x02, "4:3"),
        (0x03, "16:9"),
        (0x04, "4:3 Letterbox middle"),
        (0x05, "4:3 Letterbox top"),
        (0x06, "4:3 Letterbox bottom"),
        (0xFF, "Blank picture"),
    ]
)

ml_destselectordict = dict(
    [
        (0x00, "Video Source"),
        (0x01, "Audio Source"),
        (0x05, "V.TAPE/V.MEM"),
        (0x0F, "All Products"),
        (0x1B, "MLGW"),
    ]
)

reverse_ml_destselectordict = {v.upper(): k for k, v in ml_destselectordict.items()}


# MasterLink Source Constants
ML_SRC_NONE = 0x00
ML_SRC_TV = 0x0B
ML_SRC_V_MEM = 0x15
ML_SRC_DVD2 = 0x16
ML_SRC_DTV = 0x1F
ML_SRC_DVD = 0x29
ML_SRC_V_AUX = 0x33
ML_SRC_DOORCAM = 0x3E
ML_SRC_PC = 0x47
ML_SRC_RADIO = 0x6F
ML_SRC_A_MEM = 0x79
ML_SRC_N_MUSIC = 0x7A
ML_SRC_CD = 0x8D
ML_SRC_A_AUX = 0x97
ML_SRC_N_RADIO = 0xA1
ML_SRC_ALL = 0xFE  # Dummy for 'Listen for all sources', have also seen 0xFF as "all"


ml_selectedsourcedict = dict(
    [
        (ML_SRC_NONE, "NONE"),
        (ML_SRC_TV, "TV"),
        (ML_SRC_V_MEM, "V.MEM"),
        (ML_SRC_DVD2, "DVD2"),
        (ML_SRC_DTV, "DTV"),
        (ML_SRC_DVD, "DVD"),
        (ML_SRC_V_AUX, "V.AUX"),
        (ML_SRC_DOORCAM, "DOORCAM"),
        (ML_SRC_PC, "PC"),
        (ML_SRC_RADIO, "RADIO"),
        (ML_SRC_A_MEM, "A.MEM"),
        (ML_SRC_N_MUSIC, "N.MUSIC"),
        (ML_SRC_CD, "CD"),
        (ML_SRC_A_AUX, "A.AUX"),
        (ML_SRC_N_RADIO, "N.RADIO"),
        (ML_SRC_ALL, "<ALL>"),
    ]
)

reverse_ml_selectedsourcedict = {v.upper(): k for k, v in ml_selectedsourcedict.items()}

# The gateway publishes a "UI type" for every source: the installer's choice, on the gateway's
# Programming > Sources page, of which controls a client should show for it ("major.minor",
# e.g. "4.0" CD, "8.13" Blu-ray, "15.0" TV). These are the major numbers of the types that
# stand for something with a transport:
#   2 A.MEM, 4 CD, 8 DVD / Blu-ray, 9 N.MUSIC, 14 TAPE, 16 VTR, 18 V.MEM
# The others are 0 Generic, 1 Selection only, 10 N.RADIO, 11 PC, 12 PHONO, 13 RADIO, 15 TV,
# 19 DTV.
MLGW_UI_TYPES_WITH_TRANSPORT = (2, 4, 8, 9, 14, 16, 18)

ml_selectedsource_type_dict = dict(
    [
        ("VIDEO", (ML_SRC_TV, ML_SRC_V_MEM, ML_SRC_DVD2, ML_SRC_DTV, ML_SRC_DVD, ML_SRC_V_AUX, ML_SRC_DOORCAM)),
        ("VIDEO_PAUSABLE", (ML_SRC_DVD2, ML_SRC_DVD)),
        ("AUDIO", (ML_SRC_RADIO, ML_SRC_A_MEM, ML_SRC_N_MUSIC, ML_SRC_N_RADIO, ML_SRC_CD, ML_SRC_A_AUX, ML_SRC_PC)),
        ("AUDIO_PAUSABLE", (ML_SRC_CD, ML_SRC_N_MUSIC)),
    ]
)

# What the info types of an EXTENDED_SOURCE_INFORMATION telegram mean for each source, as the
# media player attribute they fill. Radio genre and country are shown together as the artist.
# Types not listed carry nothing to show: for N.MUSIC 1 is the genre, 5 the coloured list the
# track is on and 6 always "Unknown"; for N.RADIO 1 is uninitialised memory.
_ML_TRACK_INFO_FIELDS = {2: "media_album_name", 3: "media_artist", 4: "media_title"}
_ML_RADIO_INFO_FIELDS = {2: "radio_genre", 3: "radio_country", 4: "media_title"}
ML_EXTENDED_INFO_FIELDS = {
    "A.MEM": _ML_TRACK_INFO_FIELDS,
    "CD": _ML_TRACK_INFO_FIELDS,
    "N.MUSIC": _ML_TRACK_INFO_FIELDS,
    "RADIO": _ML_RADIO_INFO_FIELDS,
    "N.RADIO": _ML_RADIO_INFO_FIELDS,
}
# What a source sends in place of a field it has no value for.
ML_EXTENDED_INFO_PLACEHOLDERS = ("", "unknown genre", "unknown album", "unknown artist")


beo4_commanddict = dict(
    [
        # Source selection:
        (0x0C, "Standby"),
        (0x47, "Sleep"),
        (0x80, "TV"),
        (0x81, "Radio"),
        (0x82, "V.Aux"),
        (0x83, "A.Aux"),
        (0x84, "Media"),
        (0x85, "V.Mem"),
        (0x86, "DVD"),
        (0x87, "Camera"),
        (0x88, "Text"),
        (0x8A, "DTV"),
        (0x8B, "PC"),
        (0x8C, "Web"),
        (0x8D, "Doorcam"),
        (0x8E, "Photo"),
        (0x90, "USB2"),
        (0x91, "A.Mem"),
        (0x92, "CD"),
        (0x93, "N.Radio"),
        (0x94, "N.Music"),
        (0x95, "Server"),
        (0x96, "Spotify"),
        (0x97, "CD2 / Join"),
        (0xBF, "AV"),
        (0xFA, "P-IN-P"),
        # Digits:
        (0x00, "Digit-0"),
        (0x01, "Digit-1"),
        (0x02, "Digit-2"),
        (0x03, "Digit-3"),
        (0x04, "Digit-4"),
        (0x05, "Digit-5"),
        (0x06, "Digit-6"),
        (0x07, "Digit-7"),
        (0x08, "Digit-8"),
        (0x09, "Digit-9"),
        # Source control:
        (0x1E, "Step Up"),
        (0x1F, "Step Down"),
        (0x32, "Rewind"),
        (0x33, "Return"),
        (0x34, "Wind"),
        (0x35, "Go / Play"),
        (0x36, "Stop"),
        (0xD4, "Yellow"),
        (0xD5, "Green"),
        (0xD8, "Blue"),
        (0xD9, "Red"),
        # Sound and picture control
        (0x0D, "Mute"),
        (0x1C, "P.Mute"),
        (0x2A, "Format"),
        (0x44, "Sound / Speaker"),
        (0x5C, "Menu"),
        (0x60, "Volume Up"),
        (0x64, "Volume Down"),
        (0xDA, "Cinema_On"),
        (0xDB, "Cinema_Off"),
        # Other controls:
        (0xF7, "Stand"),
        (0x0A, "Clear"),
        (0x0B, "Store"),
        (0x0E, "Reset"), # Shift-Mute
        (0x14, "Back"),
        (0x15, "MOTS"),
        (0x17, "Shift-CD"),
        (0x20, "Goto"),
        (0x22, "Shift-Play"),
        (0x24, "Shift-Goto"),
        (0x28, "Show Clock"),
        (0x2D, "Eject"),
        (0x37, "Record"),
        (0x38, "Shift-Stop"),
        (0x3F, "Medium Select"),
        (0x46, "Sound"),
        (0x7F, "Exit"),
        (0xC0, "Shift-0"), # Also: Edit
        (0xC1, "Shift-1"), # Also: Random
        (0xC2, "Shift-2"),
        (0xC3, "Shift-3"), # Also: Repeat
        (0xC4, "Shift-4"), # Also: Select
        (0xC5, "Shift-5"),
        (0xC6, "Shift-6"),
        (0xC7, "Shift-7"),
        (0xC8, "Shift-8"),
        (0xC9, "Shift-9"),
        # Continue functionality:
        (0x70, "Rewind Repeat"),
        (0x71, "Wind Repeat"),
        (0x72, "Step_UP Repeat"),
        (0x73, "Step_DW Repeat"),
        (0x75, "Go Repeat"),
        (0x76, "Green Repeat"),
        (0x77, "Yellow Repeat"),
        (0x78, "Blue Repeat"),
        (0x79, "Red Repeat"),
        (0x7E, "Key Release"),
        # Functions:
        (0x40, "Guide"),
        (0x43, "Info"),
        # Cursor functions:
        (0x13, "Select"),
        (0xCA, "Cursor_Up"),
        (0xCB, "Cursor_Down"),
        (0xCC, "Cursor_Left"),
        (0xCD, "Cursor_Right"),
        # Light / Control commands
        (0x9B, "Light"),
        (0x9C, "Command"),
        (0x58, "Light Timeout"),
        # FUNCTION codes
        (0x0F, "FUNCTION_1"),
        (0x10, "FUNCTION_2"),
        (0x11, "FUNCTION_3"),
        (0x12, "FUNCTION_4"),
        (0x19, "FUNCTION_5"),
        (0x1A, "FUNCTION_6"),
        (0x21, "FUNCTION_7"),
        (0x22, "FUNCTION_8"),
        (0x23, "FUNCTION_9"),
        (0x24, "FUNCTION_10"),
        (0x25, "FUNCTION_11"),
        (0x26, "FUNCTION_12"),
        (0x27, "FUNCTION_13"),
        (0x39, "FUNCTION_14"),
        (0x3A, "FUNCTION_15"),
        (0x3B, "FUNCTION_16"),
        (0x3C, "FUNCTION_17"),
        (0x3D, "FUNCTION_18"),
        (0x3E, "FUNCTION_19"),
        (0x4B, "FUNCTION_20"),
        (0x4C, "FUNCTION_21"),
        (0x50, "FUNCTION_22"),
        (0x51, "FUNCTION_23"),
        (0x7D, "FUNCTION_24"),
        (0xA5, "FUNCTION_25"),
        (0xA6, "FUNCTION_26"),
        (0xA9, "FUNCTION_27"),
        (0xAA, "FUNCTION_28"),
        (0xDD, "FUNCTION_29"),
        (0xDE, "FUNCTION_30"),
        (0xE0, "FUNCTION_31"),
        (0xE1, "FUNCTION_32"),
        (0xE2, "FUNCTION_33"),
        (0xE6, "FUNCTION_34"),
        (0xE7, "FUNCTION_35"),
        (0xF2, "FUNCTION_36"),
        (0xF3, "FUNCTION_37"),
        (0xF4, "FUNCTION_38"),
        (0xF5, "FUNCTION_39"),
        (0xF6, "FUNCTION_40"),        
        #  Dummy for 'Listen for all commands'
        (0xFF, "<all>"),
    ]
)

BEO4_CMDS = {v.upper(): k for k, v in beo4_commanddict.items()}


# ########################################################################################
# ##### MLGW Protocol packet constants

mlgw_payloadtypedict = dict(
    [
        (0x01, "Beo4 Command"),
        (0x02, "Source Status"),
        (0x03, "Pict&Snd Status"),
        (0x04, "Light and Control command"),
        (0x05, "All standby notification"),
        (0x06, "BeoRemote One control command"),
        (0x07, "BeoRemote One source selection"),
        (0x20, "MLGW virtual button event"),
        (0x30, "Login request"),
        (0x31, "Login status"),
        (0x32, "Change password request"),
        (0x33, "Change password response"),
        (0x34, "Secure login request"),
        (0x36, "Ping"),
        (0x37, "Pong"),
        (0x38, "Configuration change notification"),
        (0x39, "Request Serial Number"),
        (0x3A, "Serial Number"),
        (0x40, "Location based event"),
    ]
)

MLGW_PL = {v.upper(): k for k, v in mlgw_payloadtypedict.items()}


mlgw_virtualactiondict = dict([(0x01, "PRESS"), (0x02, "HOLD"), (0x03, "RELEASE")])

reverse_mlgw_virtualactiondict = {
    v.upper(): k for k, v in mlgw_virtualactiondict.items()
}

### for '0x03: Picture and Sound Status'
mlgw_soundstatusdict = dict([(0x00, "Not muted"), (0x01, "Muted")])

reverse_mlgw_soundstatusdict = {v.upper(): k for k, v in mlgw_soundstatusdict.items()}

# Volume as reported in a Picture and Sound Status message: 0 to 90 (MLGW Protocol
# specification, 8.4 Volume level).
MLGW_MAX_VOLUME = 90

mlgw_speakermodedict = dict(
    [
        (0x01, "Center channel"),
        (0x02, "2ch stereo"),
        (0x03, "Front surround"),
        (0x04, "4ch stereo"),
        (0x05, "Full surround"),
        #  Dummy for 'Listen for all modes'
        (0xFD, "<all>"),
    ]
)

reverse_mlgw_speakermodedict = {v.upper(): k for k, v in mlgw_speakermodedict.items()}

mlgw_screenmutedict = dict([(0x00, "not muted"), (0x01, "muted")])

mlgw_screenactivedict = dict([(0x00, "not active"), (0x01, "active")])

mlgw_cinemamodedict = dict([(0x00, "Cinemamode=off"), (0x01, "Cinemamode=on")])

mlgw_stereoindicatordict = dict([(0x00, "Mono"), (0x01, "Stereo")])

### for '0x04: Light and Control command'
mlgw_lctypedict = dict([(0x01, "LIGHT"), (0x02, "CONTROL")])

### for '0x31: Login Status
mlgw_loginstatusdict = dict([(0x00, "OK"), (0x01, "FAIL")])
