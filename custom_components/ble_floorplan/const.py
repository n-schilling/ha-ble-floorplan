"""Constants for BLE Floorplan."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "ble_floorplan"
NAME: Final = "BLE Floorplan"

# Option of the entry: a sensor per coordinate of every tracker; off, the
# coordinates are only attributes of the room sensor
CONF_POSITION_SENSORS: Final = "position_sensors"
DEFAULT_POSITION_SENSORS: Final = False

# The floor plan, the scanners and the trackers live in a versioned store of
# their own: they are too large for the options of the config entry
STORAGE_KEY: Final = f"{DOMAIN}.floorplan"
STORAGE_VERSION: Final = 1
# The calibration runs: raw RSSI of every scanner while a tracker sits at a
# known place; a store of their own, they are only read for the adjustment
CALIBRATION_STORAGE_KEY: Final = f"{DOMAIN}.calibration"
CALIBRATION_STORAGE_VERSION: Final = 1
# A running calibration is written to storage this long after a new sample
CALIBRATION_SAVE_DELAY_SECONDS: Final = 10.0
# A scanner needs this many samples in a run for the run to count for it
CALIBRATION_MIN_SAMPLES: Final = 3
# A run closer than this to a scanner counts as this far, so the logarithm stays finite
CALIBRATION_MIN_DISTANCE: Final = 0.05
# Guided runs: a scanner has enough with this many samples, or earlier with
# CALIBRATION_GOOD_SAMPLES whose mean is known to CALIBRATION_GOOD_ERROR dB
# (standard error); a scanner that hears the tracker less often than
# CALIBRATION_WEAK_RATE per second does not hold the run up
CALIBRATION_TARGET_SAMPLES: Final = 30
CALIBRATION_GOOD_SAMPLES: Final = 15
CALIBRATION_GOOD_ERROR: Final = 1.0
CALIBRATION_WEAK_RATE: Final = 0.1
# A run that ends by itself takes at least this long, and at most the maximum
CALIBRATION_AUTO_MIN_SECONDS: Final = 45.0
CALIBRATION_AUTO_MAX_SECONDS: Final = 300.0
# A scanner moved by more than this since a run makes the run describe another setup
CALIBRATION_SETUP_TOLERANCE: Final = 0.05

# The timeline: one store per day (UTC) with the track of every tracker, and
# an index of the days that are stored
HISTORY_STORAGE_KEY: Final = f"{DOMAIN}.history"
HISTORY_STORAGE_VERSION: Final = 1
# Today's track is written to storage this long after a new point
HISTORY_SAVE_DELAY_SECONDS: Final = 60.0
# A point goes into the track when the position moved this far (m) …
HISTORY_MIN_MOVE: Final = 0.3
# … and the last point is this old (s); a change of room or of being seen always does
HISTORY_MIN_INTERVAL: Final = 2.0
# The timeline keeps at most this many days
HISTORY_MAX_DAYS: Final = 30

# The coverage: per tracker, day and grid cell, how well the scanners saw it
# there; kept as long as the timeline, in one store
COVERAGE_STORAGE_KEY: Final = f"{DOMAIN}.coverage"
COVERAGE_STORAGE_VERSION: Final = 1
# The coverage is written to storage this long after a new sample
COVERAGE_SAVE_DELAY_SECONDS: Final = 60.0
# Side of a grid cell (m)
COVERAGE_CELL: Final = 0.5
# A scanner receives a tracker well from this RSSI on (dBm)
COVERAGE_GOOD_RSSI: Final = -85.0
# Good scanners lie well enough around a place up to this HDOP
COVERAGE_MAX_HDOP: Final = 2.0
# A measured cell counts after this many seconds of samples
COVERAGE_MIN_SECONDS: Final = 30
# Height of a probe scanner (m), and of the tracker the model assumes without one
COVERAGE_PROBE_HEIGHT: Final = 1.0
COVERAGE_TRACKER_HEIGHT: Final = 1.0

# How often the positions are recomputed from the advertisements Home
# Assistant's Bluetooth scanners hold
UPDATE_INTERVAL_SECONDS: Final = 1.0
# An advertisement older than this counts as "not seen" by that scanner
STALE_SECONDS: Final = 30.0
# The RSSI of a scanner is the median of the samples of this window, counted
# back from the newest sample
RSSI_WINDOW_SECONDS: Final = 10.0

# The check of the positions against the runs: a position every so many seconds of a run
ACCURACY_STEP_SECONDS: Final = 5.0
# Runs this close together (m) are the same place: they are left out together
ACCURACY_SAME_PLACE: Final = 1.0
# The exponent and the wall loss tried for the smallest error; at most so many parts to check on
TUNE_ATTENUATIONS: Final = (1.5, 2.0, 2.5, 3.0, 3.5, 4.0)
TUNE_WALL_LOSSES: Final = (0.0, 1.0, 2.0, 4.0, 6.0)
TUNE_MAX_PARTS: Final = 8
# Chosen only with this many runs to check on, and when the error shrinks by at least this share
TUNE_MIN_RUNS: Final = 3
TUNE_MIN_GAIN: Final = 0.1

# Defaults of the global settings
DEFAULT_ATTENUATION: Final = 3.0
DEFAULT_REF_POWER: Final = -55.0
DEFAULT_SMOOTHING_SECONDS: Final = 20.0
DEFAULT_MIN_MOVE: Final = 0.25
DEFAULT_MAX_DISTANCE: Final = 15.0
# Motion: the shown position moves at most this fast, in m/s (0 = no limit)
DEFAULT_MAX_SPEED: Final = 1.5
# A raw position farther than this from the shown one is a jump (0 = follow at once) …
DEFAULT_JUMP_DISTANCE: Final = 2.0
# … that is followed only after the raw position stayed there this long
DEFAULT_JUMP_CONFIRM_SECONDS: Final = 3.0
# The room changes only after the position lay in the new room this long …
DEFAULT_ROOM_HOLD_SECONDS: Final = 5.0
# … and at least this far from its walls (0 = anywhere inside)
DEFAULT_ROOM_MARGIN: Final = 0.3
# Floors: the height of a floor's rooms when not given, in metres
DEFAULT_FLOOR_HEIGHT: Final = 2.5
# The tracker changes floors after another floor fitted the scanners better by
# this much (RMS of the misses in metres) for this long
DEFAULT_FLOOR_MARGIN: Final = 0.5
DEFAULT_FLOOR_HOLD_SECONDS: Final = 10.0
# A ceiling between scanner and tracker weakens the signal by this much, in dB
DEFAULT_FLOOR_LOSS: Final = 10.0
# A position this close to stairs may take them to the other floor, in metres
STAIRS_TOLERANCE: Final = 1.0
# A scanner whose circle misses the position by more than this loses weight (0 = off)
DEFAULT_ROBUST_RESIDUAL: Final = 1.0
# A tracker counts as away once no scanner saw it this long (s)
DEFAULT_AWAY_SECONDS: Final = 120.0
# What a wall between scanner and tracker takes from the signal (dB); 0 is off
DEFAULT_WALL_LOSS: Final = 0.0
# A wall crossed this close to the scanner or the tracker does not count: it
# is the wall the scanner is mounted on, or the tracker leans against (m)
WALL_NEAR: Final = 0.03
# Crossings this close together are one wall: rooms side by side share it (m)
WALL_MERGE: Final = 0.25
# A measured position at most this far behind a wall is noise: the shown one
# stays in its room, sliding along the wall, and takes no way round by a door (m)
DEFAULT_WALL_TOLERANCE: Final = 0.5
# A door whose contact says closed counts as open this many seconds longer:
# the shown position lags behind, and someone who shuts the door behind them is out
DEFAULT_DOOR_HOLD_SECONDS: Final = 60.0
# Height uncertainty: without its own range, a tracker is taken to be this far
# above or below its height (m)
DEFAULT_HEIGHT_SPREAD: Final = 0.4
# How much the RSSI of a scanner scatters (dB): weighs the distance a height
# range leaves open against the distance the signal leaves open
RSSI_SCATTER_DB: Final = 4.0
# Days of the timeline (0 = off)
DEFAULT_HISTORY_DAYS: Final = 0
# A scanner counts as active when it received anything this recently (s)
SCANNER_ACTIVE_SECONDS: Final = 60.0
# Scanner quality, kept per hour for this many hours (a setting), stored on the way
DEFAULT_QUALITY_HOURS: Final = 24
QUALITY_MAX_HOURS: Final = 720
QUALITY_STORAGE_KEY: Final = f"{DOMAIN}.quality"
QUALITY_STORAGE_VERSION: Final = 1
QUALITY_SAVE_DELAY_SECONDS: Final = 300.0
# A tracker counts for the reception once its best scanner took this many advertisements
QUALITY_MIN_TRACKER_SAMPLES: Final = 60
# Reception against the best scanner: good from, fair from
QUALITY_RATE_GOOD: Final = 0.6
QUALITY_RATE_FAIR: Final = 0.35
# Misses are taken where this many other scanners place the tracker
QUALITY_MIN_SCANNERS: Final = 3
# Fidelity needs this many misses; their spread in metres is good up to, fair up to
QUALITY_MIN_MISSES: Final = 300
QUALITY_SPREAD_GOOD: Final = 1.5
QUALITY_SPREAD_FAIR: Final = 3.0
# A miss larger than this counts as an outlier, in metres
QUALITY_OUTLIER: Final = 2.5
# The trackers must lie in enough directions around the scanner (determinant of
# the spread of the direction vectors, at most 0.25) for a shift, and it must be this large (m)
QUALITY_DIRECTIONS: Final = 0.03
QUALITY_SHIFT: Final = 0.75
# Contribution: share of the tracked cells of its level that get worse without the
# scanner: a lower level, or an expected position error this many times as large
QUALITY_CONTRIBUTION_ERROR: Final = 1.25
QUALITY_CONTRIBUTION_GOOD: Final = 0.1
QUALITY_CONTRIBUTION_FAIR: Final = 0.05
# How often a subscription looks for scanners that went silent or came back (s)
SCANNER_CHECK_SECONDS: Final = 10.0
# A wall is crossed only through an opening this close (m)
DOOR_TOLERANCE: Final = 0.15
# Going through a door, the position lands this far past it (m) …
DOOR_STEP: Final = 0.2
# … and stopped by a wall, this far before it
WALL_STOP: Final = 0.1

# The card and the panel, served by the integration
FRONTEND_URL_BASE: Final = f"/{DOMAIN}"
CARD_FILENAME: Final = "ble-floorplan-card.js"
PANEL_FILENAME: Final = "ble-floorplan-panel.js"
# The panel in the sidebar, for administrators: set up, calibrate, look back
PANEL_URL_PATH: Final = "ble-floorplan"
PANEL_ELEMENT: Final = "ble-floorplan-panel"
PANEL_ICON: Final = "mdi:floor-plan"

# WebSocket commands
WS_GET_FLOORPLAN: Final = f"{DOMAIN}/get_floorplan"
WS_SUBSCRIBE: Final = f"{DOMAIN}/subscribe"
WS_SET_SCANNER: Final = f"{DOMAIN}/set_scanner"
WS_SET_TRACKER: Final = f"{DOMAIN}/set_tracker"
WS_SET_SETTINGS: Final = f"{DOMAIN}/set_settings"
WS_CANDIDATES: Final = f"{DOMAIN}/candidates"
WS_SCANNER_SYSTEM: Final = f"{DOMAIN}/scanner_system"
WS_SCANNER_QUALITY: Final = f"{DOMAIN}/scanner_quality"
WS_IGNORE: Final = f"{DOMAIN}/ignore"
WS_ADD_SCANNER: Final = f"{DOMAIN}/add_scanner"
WS_ADD_TRACKER: Final = f"{DOMAIN}/add_tracker"
WS_REMOVE_SCANNER: Final = f"{DOMAIN}/remove_scanner"
WS_REMOVE_TRACKER: Final = f"{DOMAIN}/remove_tracker"
WS_GET_LAYOUT: Final = f"{DOMAIN}/get_layout"
WS_SET_LAYOUT: Final = f"{DOMAIN}/set_layout"
WS_SET_FLOORPLAN: Final = f"{DOMAIN}/set_floorplan"
WS_CALIBRATION_START: Final = f"{DOMAIN}/calibration/start"
WS_CALIBRATION_STOP: Final = f"{DOMAIN}/calibration/stop"
WS_CALIBRATION_LIST: Final = f"{DOMAIN}/calibration/list"
WS_CALIBRATION_DELETE: Final = f"{DOMAIN}/calibration/delete"
WS_CALIBRATION_CLEAR: Final = f"{DOMAIN}/calibration/clear"
WS_CALIBRATION_DELETE_STALE: Final = f"{DOMAIN}/calibration/delete_stale"
WS_CALIBRATION_SOLVE: Final = f"{DOMAIN}/calibration/solve"
WS_CALIBRATION_APPLY: Final = f"{DOMAIN}/calibration/apply"
WS_CALIBRATION_FIT: Final = f"{DOMAIN}/calibration/fit"
WS_CALIBRATION_ACCURACY: Final = f"{DOMAIN}/calibration/accuracy"
WS_HISTORY: Final = f"{DOMAIN}/history"
WS_COVERAGE_MODEL: Final = f"{DOMAIN}/coverage/model"
WS_COVERAGE_MEASURED: Final = f"{DOMAIN}/coverage/measured"
WS_COVERAGE_RESET: Final = f"{DOMAIN}/coverage/reset"
