"""The data model of the floor plan: floors, rooms, openings, stairs, scanners, trackers and settings.

Everything is validated by one schema, used by the store and the WebSocket
commands alike, and kept as immutable dataclasses.

One plan covers the whole site in one coordinate system, in metres: the
buildings (house, garage, garden house) stand where they are, and their
floors lie above each other at their elevation. Rooms, openings, stairs and
scanners belong to a floor; without floors the plan has one, the default
floor at ground level. Floors at the same elevation form a level: the house's
ground floor and the garage are one level, the upper floor another.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from dataclasses import dataclass, field, replace
import math
from typing import Any, Final, Self, cast

import probatio

from homeassistant.helpers import config_validation as cv

from .const import (
    DEFAULT_ATTENUATION,
    DEFAULT_AWAY_SECONDS,
    DEFAULT_DOOR_HOLD_SECONDS,
    DEFAULT_FLOOR_HEIGHT,
    DEFAULT_FLOOR_HOLD_SECONDS,
    DEFAULT_FLOOR_LOSS,
    DEFAULT_FLOOR_MARGIN,
    DEFAULT_HEIGHT_SPREAD,
    DEFAULT_HISTORY_DAYS,
    DEFAULT_JUMP_CONFIRM_SECONDS,
    DEFAULT_JUMP_DISTANCE,
    DEFAULT_MAX_DISTANCE,
    DEFAULT_MAX_SPEED,
    DEFAULT_MIN_MOVE,
    DEFAULT_QUALITY_HOURS,
    DEFAULT_REF_POWER,
    DEFAULT_ROBUST_RESIDUAL,
    DEFAULT_ROOM_HOLD_SECONDS,
    DEFAULT_ROOM_MARGIN,
    DEFAULT_SMOOTHING_SECONDS,
    DEFAULT_WALL_LOSS,
    DEFAULT_WALL_TOLERANCE,
    DOOR_STEP,
    DOOR_TOLERANCE,
    HISTORY_MAX_DAYS,
    QUALITY_MAX_HOURS,
    STAIRS_TOLERANCE,
    WALL_MERGE,
    WALL_NEAR,
    WALL_STOP,
)
from .geometry import (
    Point,
    bounds,
    closest_on_outline,
    closest_on_segment,
    point_in_polygon,
    point_in_rect,
    segment_intersection,
)


def _finite(value: float) -> float:
    """Reject NaN and infinity: storage would keep them as null, which no longer loads."""
    if not math.isfinite(value):
        raise probatio.Invalid("not a finite number")
    return value


NUMBER = probatio.All(probatio.Coerce(float), _finite)
POINT = probatio.ExactSequence([NUMBER, NUMBER])
LINE = probatio.ExactSequence([NUMBER, NUMBER, NUMBER, NUMBER])
# What fills an opening, as the plan draws it: nothing, one leaf on hinges,
# two leaves, a sliding leaf; unset, it is drawn as a plain opening
OPENING_KINDS: Final = ("passage", "swing", "double", "sliding")
# A door or a passage: a line on a wall, of the default floor or of the floor
# named fifth; as a mapping it also tells its kind, which end of the line the
# hinges are on (a sliding leaf opens towards it), to which side of the line,
# walked from its first to its second point, it opens, and its contact sensor
OPENING = probatio.Any(
    LINE,
    probatio.ExactSequence([NUMBER, NUMBER, NUMBER, NUMBER, cv.slug]),
    probatio.Schema(
        {
            probatio.Required("line"): LINE,
            probatio.Optional("floor"): cv.slug,
            probatio.Optional("kind"): probatio.In(OPENING_KINDS),
            probatio.Optional("hinge", default="start"): probatio.In(("start", "end")),
            probatio.Optional("side", default="left"): probatio.In(("left", "right")),
            probatio.Optional("door"): cv.entity_domain("binary_sensor"),
        }
    ),
)


def _opening_floor(opening: list[Any] | dict[str, Any]) -> str | None:
    """Return the floor an opening names, None for the default floor."""
    if isinstance(opening, dict):
        return cast(str | None, opening.get("floor"))
    return cast(str, opening[4]) if len(opening) == 5 else None


def mac_address(value: Any) -> str:
    """Validate a Bluetooth address and return it upper case, as Home Assistant keeps it."""
    text = cv.string(value).upper()
    parts = text.split(":")
    if len(parts) != 6 or any(
        len(p) != 2 or not all(c in "0123456789ABCDEF" for c in p) for p in parts
    ):
        raise probatio.Invalid(f"{value} is no Bluetooth address")
    return text


def _rect_or_polygon(room: dict[str, Any]) -> dict[str, Any]:
    """A room is a rectangle (x, y, w, h) or a polygon (points), not both, not neither."""
    has_rect = all(k in room for k in ("x", "y", "w", "h"))
    has_points = "points" in room
    if has_rect == has_points:
        raise probatio.Invalid("a room needs either x, y, w and h or points")
    if has_rect and (room["w"] <= 0 or room["h"] <= 0):
        raise probatio.Invalid("w and h of a room must be positive")
    return room


def _rect_to_points(item: dict[str, Any]) -> dict[str, Any]:
    """Stairs keep their outline as points; a rectangle is turned into them."""
    _rect_or_polygon(item)
    if "points" not in item:
        x, y, w, h = item.pop("x"), item.pop("y"), item.pop("w"), item.pop("h")
        item["points"] = [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]
    return item


def _one_address(tracker: dict[str, Any]) -> dict[str, Any]:
    """A tracker has a fixed address or refers to a Private BLE Device, not both."""
    if ("address" in tracker) == ("device_id" in tracker):
        raise probatio.Invalid("a tracker needs either address or device_id")
    return tracker


def _height_range(tracker: dict[str, Any]) -> dict[str, Any]:
    """A tracker's own height range runs from low to high."""
    low, high = tracker.get("height_min"), tracker.get("height_max")
    if low is not None and high is not None and low > high:
        raise probatio.Invalid("height_min must not be above height_max")
    return tracker


def _unique_keys(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    keys = [item["key"] for item in items]
    if len(set(keys)) != len(keys):
        raise probatio.Invalid("keys must be unique")
    return items


def _one_tracker_per_device(trackers: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Two trackers of one address or one Private BLE Device would share a device in Home Assistant."""
    for name in ("address", "device_id"):
        values = [t[name] for t in trackers if t.get(name)]
        if len(set(values)) != len(values):
            raise probatio.Invalid(f"two trackers have the same {name}")
    return trackers


# The name of a scanner or a tracker as the page sets it: not empty, and short
# enough for a device name
NAME_MAX = 80
NAME = probatio.All(cv.string, probatio.Strip, probatio.Length(min=1, max=NAME_MAX))

ROOM_SCHEMA = probatio.All(
    probatio.Schema(
        {
            probatio.Optional("name", default=""): cv.string,
            probatio.Optional("x"): NUMBER,
            probatio.Optional("y"): NUMBER,
            probatio.Optional("w"): NUMBER,
            probatio.Optional("h"): NUMBER,
            probatio.Optional("points"): probatio.All([POINT], probatio.Length(min=3)),
            probatio.Optional("zone", default=False): cv.boolean,
            probatio.Optional("outdoor", default=False): cv.boolean,
            probatio.Optional("lx"): NUMBER,
            probatio.Optional("ly"): NUMBER,
            probatio.Optional("fs"): NUMBER,
            probatio.Optional("rot"): NUMBER,
            probatio.Optional("label", default=True): cv.boolean,
            # false: trackers are still placed in it, but it is left out of the
            # coverage, the scanners' contribution and the guide for runs
            probatio.Optional("tracked", default=True): cv.boolean,
            # The area of Home Assistant the room stands for
            probatio.Optional("area"): cv.string,
            # The floor it lies on; the default floor without
            probatio.Optional("floor"): cv.slug,
        }
    ),
    _rect_or_polygon,
)

FLOOR_SCHEMA = probatio.Schema(
    {
        probatio.Required("key"): cv.slug,
        probatio.Optional("name", default=""): cv.string,
        # The building the floor belongs to; floors with the same name form one
        probatio.Optional("building", default=""): cv.string,
        # Height of the floor above the ground of the site, in metres
        probatio.Optional("elevation", default=0.0): NUMBER,
        # Height of its rooms, in metres
        probatio.Optional("height", default=DEFAULT_FLOOR_HEIGHT): probatio.All(
            NUMBER, probatio.Range(min=0.5)
        ),
        # The floor of Home Assistant it stands for
        probatio.Optional("ha_floor"): cv.string,
    }
)

STAIRS_SCHEMA = probatio.All(
    probatio.Schema(
        {
            probatio.Required("floor"): cv.slug,
            probatio.Required("to"): cv.slug,
            probatio.Optional("x"): NUMBER,
            probatio.Optional("y"): NUMBER,
            probatio.Optional("w"): NUMBER,
            probatio.Optional("h"): NUMBER,
            probatio.Optional("points"): probatio.All([POINT], probatio.Length(min=3)),
        }
    ),
    _rect_to_points,
)

SCANNER_SCHEMA = probatio.Schema(
    {
        probatio.Required("key"): cv.slug,
        probatio.Required("name"): cv.string,
        probatio.Required("source"): mac_address,
        probatio.Optional("x", default=0.0): NUMBER,
        probatio.Optional("y", default=0.0): NUMBER,
        probatio.Optional("z", default=0.0): NUMBER,
        probatio.Optional("rssi_offset", default=0.0): NUMBER,
        probatio.Optional("paused", default=False): cv.boolean,
        probatio.Optional("floor"): cv.slug,
    }
)

TRACKER_SCHEMA = probatio.All(
    probatio.Schema(
        {
            probatio.Required("key"): cv.slug,
            probatio.Required("name"): cv.string,
            probatio.Optional("address"): mac_address,
            probatio.Optional("device_id"): cv.string,
            probatio.Optional("height", default=0.0): NUMBER,
            probatio.Optional("ref_power", default=None): probatio.Any(None, NUMBER),
            # Where it may be carried: its own range of heights, else height ± height_spread
            probatio.Optional("height_min", default=None): probatio.Any(None, NUMBER),
            probatio.Optional("height_max", default=None): probatio.Any(None, NUMBER),
            probatio.Optional("paused", default=False): cv.boolean,
        }
    ),
    _one_address,
    _height_range,
)

SETTINGS_SCHEMA = probatio.Schema(
    {
        probatio.Optional("attenuation", default=DEFAULT_ATTENUATION): probatio.All(
            NUMBER, probatio.Range(min=1.0, max=6.0)
        ),
        probatio.Optional("ref_power_default", default=DEFAULT_REF_POWER): probatio.All(
            NUMBER, probatio.Range(min=-127.0, max=0.0)
        ),
        probatio.Optional("smoothing_seconds", default=DEFAULT_SMOOTHING_SECONDS): probatio.All(
            NUMBER, probatio.Range(min=0.0)
        ),
        probatio.Optional("min_move", default=DEFAULT_MIN_MOVE): probatio.All(
            NUMBER, probatio.Range(min=0.0)
        ),
        probatio.Optional("max_distance", default=DEFAULT_MAX_DISTANCE): probatio.All(
            NUMBER, probatio.Range(min=0.1)
        ),
        probatio.Optional("clamp", default=True): cv.boolean,
        probatio.Optional("clamp_outdoor", default=False): cv.boolean,
        probatio.Optional("max_speed", default=DEFAULT_MAX_SPEED): probatio.All(
            NUMBER, probatio.Range(min=0.0)
        ),
        probatio.Optional("jump_distance", default=DEFAULT_JUMP_DISTANCE): probatio.All(
            NUMBER, probatio.Range(min=0.0)
        ),
        probatio.Optional(
            "jump_confirm_seconds", default=DEFAULT_JUMP_CONFIRM_SECONDS
        ): probatio.All(NUMBER, probatio.Range(min=0.0)),
        probatio.Optional("room_hold_seconds", default=DEFAULT_ROOM_HOLD_SECONDS): probatio.All(
            NUMBER, probatio.Range(min=0.0)
        ),
        probatio.Optional("room_margin", default=DEFAULT_ROOM_MARGIN): probatio.All(
            NUMBER, probatio.Range(min=0.0)
        ),
        probatio.Optional("robust_residual", default=DEFAULT_ROBUST_RESIDUAL): probatio.All(
            NUMBER, probatio.Range(min=0.0)
        ),
        probatio.Optional("walls", default=True): cv.boolean,
        probatio.Optional("exterior_doors", default=True): cv.boolean,
        probatio.Optional("wall_tolerance", default=DEFAULT_WALL_TOLERANCE): probatio.All(
            NUMBER, probatio.Range(min=0.0, max=3.0)
        ),
        probatio.Optional("closed_doors", default=False): cv.boolean,
        probatio.Optional("door_hold_seconds", default=DEFAULT_DOOR_HOLD_SECONDS): probatio.All(
            NUMBER, probatio.Range(min=0.0, max=600.0)
        ),
        probatio.Optional("stairs_only", default=True): cv.boolean,
        probatio.Optional("floor_margin", default=DEFAULT_FLOOR_MARGIN): probatio.All(
            NUMBER, probatio.Range(min=0.0)
        ),
        probatio.Optional("floor_hold_seconds", default=DEFAULT_FLOOR_HOLD_SECONDS): probatio.All(
            NUMBER, probatio.Range(min=0.0)
        ),
        probatio.Optional("floor_loss", default=DEFAULT_FLOOR_LOSS): probatio.All(
            NUMBER, probatio.Range(min=0.0, max=40.0)
        ),
        probatio.Optional("wall_loss", default=DEFAULT_WALL_LOSS): probatio.All(
            NUMBER, probatio.Range(min=0.0, max=30.0)
        ),
        probatio.Optional("away_seconds", default=DEFAULT_AWAY_SECONDS): probatio.All(
            NUMBER, probatio.Range(min=0.0)
        ),
        probatio.Optional("height_uncertainty", default=True): cv.boolean,
        probatio.Optional("height_spread", default=DEFAULT_HEIGHT_SPREAD): probatio.All(
            NUMBER, probatio.Range(min=0.0, max=3.0)
        ),
        probatio.Optional("history_days", default=DEFAULT_HISTORY_DAYS): probatio.All(
            probatio.Coerce(int), probatio.Range(min=0, max=HISTORY_MAX_DAYS)
        ),
        probatio.Optional("quality_hours", default=DEFAULT_QUALITY_HOURS): probatio.All(
            probatio.Coerce(int), probatio.Range(min=1, max=QUALITY_MAX_HOURS)
        ),
    }
)

# Correction per pair scanner x tracker in dB: {scanner key: {tracker key: dB}}
PAIR_OFFSETS_SCHEMA = probatio.Schema({cv.slug: {cv.slug: NUMBER}})


def _floor_references(plan: dict[str, Any]) -> dict[str, Any]:
    """Every floor named must exist; stairs join two different floors; one level per floor name pair."""
    keys = {f["key"] for f in plan["floors"]}
    named = [r.get("floor") for r in plan["rooms"]]
    named += [s.get("floor") for s in plan["scanners"]]
    named += [_opening_floor(o) for o in plan["openings"]]
    for stairs in plan["stairs"]:
        named += [stairs["floor"], stairs["to"]]
        if stairs["floor"] == stairs["to"]:
            raise probatio.Invalid("stairs join two different floors")
    for key in named:
        if key is not None and key not in keys:
            raise probatio.Invalid(f"no floor {key}")
    return plan


FLOORPLAN_SCHEMA = probatio.All(
    probatio.Schema(
        {
            probatio.Optional("floors", default=list): probatio.All([FLOOR_SCHEMA], _unique_keys),
            probatio.Optional("rooms", default=list): [ROOM_SCHEMA],
            probatio.Optional("openings", default=list): [OPENING],
            probatio.Optional("stairs", default=list): [STAIRS_SCHEMA],
            probatio.Optional("scanners", default=list): probatio.All(
                [SCANNER_SCHEMA], _unique_keys
            ),
            probatio.Optional("trackers", default=list): probatio.All(
                [TRACKER_SCHEMA], _unique_keys, _one_tracker_per_device
            ),
            probatio.Optional("settings", default=dict): SETTINGS_SCHEMA,
            probatio.Optional("pair_offsets", default=dict): PAIR_OFFSETS_SCHEMA,
            # Suggestions of the page that are not wanted: scanner:<source>,
            # device:<device id> or address:<address>
            probatio.Optional("ignored", default=list): [cv.string],
        }
    ),
    _floor_references,
)

type PairOffsets = Mapping[str, Mapping[str, float]]


def _clean(data: dict[str, Any]) -> dict[str, Any]:
    """Drop the optional values that are not set."""
    return {k: v for k, v in data.items() if v is not None}


@dataclass(frozen=True, slots=True)
class Room:
    """A room: a rectangle or a polygon, with its label options."""

    name: str
    x: float | None = None
    y: float | None = None
    w: float | None = None
    h: float | None = None
    points: tuple[Point, ...] | None = None
    zone: bool = False
    outdoor: bool = False
    lx: float | None = None
    ly: float | None = None
    fs: float | None = None
    rot: float | None = None
    label: bool = True
    # False: placed in, but left out of the coverage and the guide
    tracked: bool = True
    # Area id of Home Assistant
    area: str | None = None
    # Key of the floor it lies on; "" is the default floor of a plan without floors
    floor: str = ""

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        """Build a room from validated data."""
        points = data.get("points")
        return cls(
            name=data["name"],
            x=data.get("x"),
            y=data.get("y"),
            w=data.get("w"),
            h=data.get("h"),
            points=tuple((p[0], p[1]) for p in points) if points is not None else None,
            zone=data["zone"],
            outdoor=data["outdoor"],
            lx=data.get("lx"),
            ly=data.get("ly"),
            fs=data.get("fs"),
            rot=data.get("rot"),
            label=data["label"],
            tracked=data["tracked"],
            area=data.get("area"),
            floor=data.get("floor", ""),
        )

    def as_dict(self) -> dict[str, Any]:
        """Return the room as stored and sent to the card."""
        return _clean(
            {
                "name": self.name,
                "x": self.x,
                "y": self.y,
                "w": self.w,
                "h": self.h,
                "points": [list(p) for p in self.points] if self.points is not None else None,
                "zone": self.zone,
                "outdoor": self.outdoor,
                "lx": self.lx,
                "ly": self.ly,
                "fs": self.fs,
                "rot": self.rot,
                "label": self.label,
                # Only when it is left out, so plans without stay as they were
                "tracked": None if self.tracked else False,
                "area": self.area,
                "floor": self.floor or None,
            }
        )

    @property
    def corners(self) -> tuple[Point, ...]:
        """Return the outline, clockwise for a rectangle, as given for a polygon."""
        if self.points is not None:
            return self.points
        assert (
            self.x is not None and self.y is not None and self.w is not None and self.h is not None
        )
        return (
            (self.x, self.y),
            (self.x + self.w, self.y),
            (self.x + self.w, self.y + self.h),
            (self.x, self.y + self.h),
        )

    def contains(self, x: float, y: float) -> bool:
        """Return whether the point lies in the room."""
        if self.points is not None:
            return point_in_polygon(self.points, x, y)
        assert (
            self.x is not None and self.y is not None and self.w is not None and self.h is not None
        )
        return point_in_rect(self.x, self.y, self.w, self.h, x, y)


@dataclass(frozen=True, slots=True)
class Scanner:
    """A Bluetooth scanner at a fixed place."""

    key: str
    name: str
    # The address Home Assistant knows the scanner by (scanner.source)
    source: str
    x: float = 0.0
    y: float = 0.0
    # Height above the floor in metres
    z: float = 0.0
    # Added to the reference power for this scanner, in dB
    rssi_offset: float = 0.0
    # Paused by the user: left out of the positions and of the active scanners until resumed
    paused: bool = False
    # Key of the floor it stands on; z counts from that floor
    floor: str = ""

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        """Build a scanner from validated data."""
        return cls(**data)

    def as_dict(self) -> dict[str, Any]:
        """Return the scanner as stored and sent to the card."""
        return (
            {
                "key": self.key,
                "name": self.name,
                "source": self.source,
                "x": self.x,
                "y": self.y,
                "z": self.z,
                "rssi_offset": self.rssi_offset,
            }
            | ({"paused": True} if self.paused else {})
            | ({"floor": self.floor} if self.floor else {})
        )


@dataclass(frozen=True, slots=True)
class Tracker:
    """A tracked device: a fixed address or a Private BLE Device of Home Assistant."""

    key: str
    name: str
    address: str | None = None
    # Device registry id of the Private BLE Device whose current address is tracked
    device_id: str | None = None
    # Height above the floor in metres, usually where it is worn or carried
    height: float = 0.0
    # RSSI at one metre in dBm; None takes the default of the settings
    ref_power: float | None = None
    # Its own range of heights it is carried at; None takes height ∓ height_spread
    height_min: float | None = None
    height_max: float | None = None
    # Paused by the user: no position, its entities unavailable, until resumed
    paused: bool = False

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        """Build a tracker from validated data."""
        return cls(**data)

    def as_dict(self) -> dict[str, Any]:
        """Return the tracker as stored and sent to the card."""
        return _clean(
            {
                "key": self.key,
                "name": self.name,
                "address": self.address,
                "device_id": self.device_id,
                "height": self.height,
                "ref_power": self.ref_power,
                "height_min": self.height_min,
                "height_max": self.height_max,
                # Only when paused, as the other optional values only when set
                "paused": True if self.paused else None,
            }
        )


@dataclass(frozen=True, slots=True)
class Settings:
    """The global settings of the position engine."""

    attenuation: float = DEFAULT_ATTENUATION
    ref_power_default: float = DEFAULT_REF_POWER
    smoothing_seconds: float = DEFAULT_SMOOTHING_SECONDS
    min_move: float = DEFAULT_MIN_MOVE
    max_distance: float = DEFAULT_MAX_DISTANCE
    clamp: bool = True
    clamp_outdoor: bool = False
    # Motion: top speed of the shown position in m/s, 0 for none
    max_speed: float = DEFAULT_MAX_SPEED
    # A raw position this far from the shown one is followed only after it
    # stayed there for jump_confirm_seconds; 0 follows at once
    jump_distance: float = DEFAULT_JUMP_DISTANCE
    jump_confirm_seconds: float = DEFAULT_JUMP_CONFIRM_SECONDS
    # The room changes after the position lay in the new room this long and
    # this far from its walls
    room_hold_seconds: float = DEFAULT_ROOM_HOLD_SECONDS
    room_margin: float = DEFAULT_ROOM_MARGIN
    # Scanners whose circle misses the position by more than this lose weight; 0 is off
    robust_residual: float = DEFAULT_ROBUST_RESIDUAL
    # The shown position passes walls only through openings: inside a building,
    # and where it leaves the building
    walls: bool = True
    exterior_doors: bool = True
    # A measured position at most this far behind a wall is noise: no way round by a door
    wall_tolerance: float = DEFAULT_WALL_TOLERANCE
    # A door whose contact has said closed for door_hold_seconds is a wall to
    # the shown position, as long as walls or exterior_doors hold it
    closed_doors: bool = False
    door_hold_seconds: float = DEFAULT_DOOR_HOLD_SECONDS
    # Another floor only over stairs joining the two, where the plan has any
    stairs_only: bool = True
    # Another floor once it fitted better by floor_margin for floor_hold_seconds
    floor_margin: float = DEFAULT_FLOOR_MARGIN
    floor_hold_seconds: float = DEFAULT_FLOOR_HOLD_SECONDS
    # Loss of a ceiling between scanner and tracker in dB
    floor_loss: float = DEFAULT_FLOOR_LOSS
    # Loss of a wall between scanner and tracker in dB; 0 is off
    wall_loss: float = DEFAULT_WALL_LOSS
    # A tracker no scanner saw for this long is away
    away_seconds: float = DEFAULT_AWAY_SECONDS
    # A tracker's height is taken as a range, not a fixed value: a distance it
    # leaves open counts less; without a range of its own, height ± height_spread
    height_uncertainty: bool = True
    height_spread: float = DEFAULT_HEIGHT_SPREAD
    # Days the timeline keeps; 0 records nothing
    history_days: int = DEFAULT_HISTORY_DAYS
    # Hours the scanner quality looks back over
    quality_hours: int = DEFAULT_QUALITY_HOURS

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        """Build the settings from validated data."""
        return cls(**data)

    def as_dict(self) -> dict[str, Any]:
        """Return the settings as stored and sent to the card."""
        return {
            "attenuation": self.attenuation,
            "ref_power_default": self.ref_power_default,
            "smoothing_seconds": self.smoothing_seconds,
            "min_move": self.min_move,
            "max_distance": self.max_distance,
            "clamp": self.clamp,
            "clamp_outdoor": self.clamp_outdoor,
            "max_speed": self.max_speed,
            "jump_distance": self.jump_distance,
            "jump_confirm_seconds": self.jump_confirm_seconds,
            "room_hold_seconds": self.room_hold_seconds,
            "room_margin": self.room_margin,
            "robust_residual": self.robust_residual,
            "walls": self.walls,
            "exterior_doors": self.exterior_doors,
            "wall_tolerance": self.wall_tolerance,
            "closed_doors": self.closed_doors,
            "door_hold_seconds": self.door_hold_seconds,
            "stairs_only": self.stairs_only,
            "floor_margin": self.floor_margin,
            "floor_hold_seconds": self.floor_hold_seconds,
            "floor_loss": self.floor_loss,
            "wall_loss": self.wall_loss,
            "away_seconds": self.away_seconds,
            "height_uncertainty": self.height_uncertainty,
            "height_spread": self.height_spread,
            "history_days": self.history_days,
            "quality_hours": self.quality_hours,
        }


@dataclass(frozen=True, slots=True)
class Floor:
    """A floor of a building, at its elevation above the ground of the site."""

    key: str
    name: str = ""
    # Floors with the same building name form one building; "" is the main building
    building: str = ""
    elevation: float = 0.0
    height: float = DEFAULT_FLOOR_HEIGHT
    # Floor id of Home Assistant
    ha_floor: str | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        """Build a floor from validated data."""
        return cls(**data)

    def as_dict(self) -> dict[str, Any]:
        """Return the floor as stored and sent to the card."""
        return _clean(
            {
                "key": self.key,
                "name": self.name,
                "building": self.building,
                "elevation": self.elevation,
                "height": self.height,
                "ha_floor": self.ha_floor,
            }
        )


# The floor of a plan without floors: the ground level, nameless
DEFAULT_FLOOR = Floor("")


@dataclass(frozen=True, slots=True)
class Stairs:
    """Stairs between two floors: where a tracker may go from one to the other."""

    floor: str
    to: str
    points: tuple[Point, ...]

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        """Build stairs from validated data."""
        return cls(data["floor"], data["to"], tuple((p[0], p[1]) for p in data["points"]))

    def as_dict(self) -> dict[str, Any]:
        """Return the stairs as stored and sent to the card."""
        return {"floor": self.floor, "to": self.to, "points": [list(p) for p in self.points]}

    def joins(self, a: str, b: str) -> bool:
        """Return whether the stairs join the two floors, either way."""
        return {self.floor, self.to} == {a, b}

    def near(self, x: float, y: float) -> bool:
        """Return whether the point lies on the stairs or within reach of them."""
        return (
            point_in_polygon(self.points, x, y)
            or closest_on_outline(self.points, x, y)[1] <= STAIRS_TOLERANCE
        )


# x1, y1, x2, y2, the key of the floor, the door's contact sensor ("" for
# none), its kind ("" unset), the end of its hinges and the side it opens to
type Opening = tuple[float, float, float, float, str, str, str, str, str]
PLAIN: Final = ("", "", "start", "left")


def _opening(data: list[Any] | dict[str, Any], first: str) -> Opening:
    """Return an opening as the plan keeps it, on the first floor unless it names one."""
    if isinstance(data, dict):
        x1, y1, x2, y2 = data["line"]
        door = (data.get("door", ""), data.get("kind", ""), data["hinge"], data["side"])
        return (x1, y1, x2, y2, data.get("floor") or first, *door)
    x1, y1, x2, y2 = data[:4]
    return (x1, y1, x2, y2, data[4] if len(data) == 5 else first, *PLAIN)


def _opening_data(o: Opening) -> list[Any] | dict[str, Any]:
    """Return an opening as stored: a line, a mapping for a door; defaults left out."""
    if o[5:] == PLAIN:
        return list(o[:5]) if o[4] else list(o[:4])
    data: dict[str, Any] = {"line": list(o[:4])}
    for key, value, default in zip(
        ("floor", "kind", "hinge", "side", "door"),
        (o[4], o[6], o[7], o[8], o[5]),
        ("", "", "start", "left", ""),
        strict=True,
    ):
        if value != default:
            data[key] = value
    return data


@dataclass(frozen=True, slots=True)
class Floorplan:
    """The whole floor plan."""

    rooms: tuple[Room, ...] = ()
    # Doors and passages: x1, y1, x2, y2, the key of their floor, their sensor and how they open
    openings: tuple[Opening, ...] = ()
    scanners: tuple[Scanner, ...] = ()
    trackers: tuple[Tracker, ...] = ()
    settings: Settings = field(default_factory=Settings)
    # Correction of the reference power per pair scanner x tracker in dB, from
    # the calibration: the scanners' response differs from tracker to tracker
    pair_offsets: PairOffsets = field(default_factory=dict)
    floors: tuple[Floor, ...] = ()
    stairs: tuple[Stairs, ...] = ()
    # Scanners and devices the page no longer suggests
    ignored: tuple[str, ...] = ()

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        """Validate and build the floor plan; raises probatio.Invalid on bad data.

        A room, an opening or a scanner without a floor lies on the first floor.
        """
        valid = FLOORPLAN_SCHEMA(dict(data))
        floors = tuple(Floor.from_dict(f) for f in valid["floors"])
        first = floors[0].key if floors else ""
        return cls(
            rooms=tuple(
                Room.from_dict({**r, "floor": r.get("floor", first)}) for r in valid["rooms"]
            ),
            openings=tuple(_opening(o, first) for o in valid["openings"]),
            scanners=tuple(
                Scanner.from_dict({**s, "floor": s.get("floor", first)}) for s in valid["scanners"]
            ),
            trackers=tuple(Tracker.from_dict(t) for t in valid["trackers"]),
            settings=Settings.from_dict(valid["settings"]),
            pair_offsets={
                scanner: dict(trackers) for scanner, trackers in valid["pair_offsets"].items()
            },
            floors=floors,
            stairs=tuple(Stairs.from_dict(s) for s in valid["stairs"]),
            ignored=tuple(dict.fromkeys(valid["ignored"])),
        )

    def as_dict(self) -> dict[str, Any]:
        """Return the floor plan as stored and sent to the card."""
        data: dict[str, Any] = {}
        if self.floors:
            data["floors"] = [f.as_dict() for f in self.floors]
        data |= {
            "rooms": [r.as_dict() for r in self.rooms],
            "openings": [_opening_data(o) for o in self.openings],
        }
        if self.stairs:
            data["stairs"] = [s.as_dict() for s in self.stairs]
        data |= {
            "scanners": [s.as_dict() for s in self.scanners],
            "trackers": [t.as_dict() for t in self.trackers],
            "settings": self.settings.as_dict(),
            "pair_offsets": {
                scanner: dict(trackers) for scanner, trackers in self.pair_offsets.items()
            },
        }
        if self.ignored:
            data["ignored"] = list(self.ignored)
        return data

    # ---- Floors and levels ----

    @property
    def floor_list(self) -> tuple[Floor, ...]:
        """Return the floors, the default floor for a plan without."""
        return self.floors or (DEFAULT_FLOOR,)

    def floor(self, key: str) -> Floor:
        """Return the floor with the key; the default floor for an unknown one."""
        return next((f for f in self.floor_list if f.key == key), self.floor_list[0])

    @property
    def levels(self) -> tuple[float, ...]:
        """Return the elevations the floors lie at, from the lowest."""
        return tuple(sorted({f.elevation for f in self.floor_list}))

    def on_level(self, elevation: float) -> Floorplan:
        """Return the plan of one level: only the rooms and openings of its floors.

        Scanners, trackers and settings stay; the extent becomes that of the
        level's rooms. A plan of one level is itself.
        """
        if len(self.levels) == 1:
            return self
        keys = {f.key for f in self.floor_list if f.elevation == elevation}
        return replace(
            self,
            rooms=tuple(r for r in self.rooms if r.floor in keys),
            openings=tuple(o for o in self.openings if o[4] in keys),
            stairs=tuple(s for s in self.stairs if s.floor in keys or s.to in keys),
        )

    def ceilings(self, scanner: Scanner, elevation: float) -> int:
        """Return how many levels lie between the scanner's and the elevation: the ceilings between."""
        levels = self.levels
        own = levels.index(self.floor(scanner.floor).elevation)
        other = levels.index(elevation) if elevation in levels else own
        return abs(own - other)

    def scanner_height(self, scanner: Scanner) -> float:
        """Return the scanner's height above the ground of the site."""
        return self.floor(scanner.floor).elevation + scanner.z

    def building_of(self, room: Room | None) -> str | None:
        """Return the building the room belongs to; None outside, or for an outdoor room."""
        if room is None or room.outdoor:
            return None
        return self.floor(room.floor).building

    def stairs_between(self, a: str, b: str) -> tuple[Stairs, ...]:
        """Return the stairs that join the two floors."""
        return tuple(s for s in self.stairs if s.joins(a, b))

    @property
    def inside_rooms(self) -> tuple[Room, ...]:
        """Return the rooms a tracker may be placed in; empty when clamping is off."""
        if not self.settings.clamp:
            return ()
        return tuple(
            r for r in self.rooms if not r.zone and (self.settings.clamp_outdoor or not r.outdoor)
        )

    @property
    def extent(self) -> tuple[float, float]:
        """Return the width and height of the plan, from the origin."""
        return bounds(r.corners for r in self.rooms)

    def scanner(self, key: str) -> Scanner | None:
        """Return the scanner with the key."""
        return next((s for s in self.scanners if s.key == key), None)

    def tracker(self, key: str) -> Tracker | None:
        """Return the tracker with the key."""
        return next((t for t in self.trackers if t.key == key), None)

    def ref_power(self, tracker: Tracker) -> float:
        """Return the reference power of the tracker: its own, or the default."""
        if tracker.ref_power is not None:
            return tracker.ref_power
        return self.settings.ref_power_default

    def height_range(self, tracker: Tracker) -> tuple[float, float] | None:
        """Return the heights the tracker is taken to be carried at; None with the uncertainty off.

        Its own height_min and height_max, else its height ∓ height_spread,
        not below the floor.
        """
        if not self.settings.height_uncertainty:
            return None
        spread = self.settings.height_spread
        low = tracker.height_min if tracker.height_min is not None else tracker.height - spread
        high = tracker.height_max if tracker.height_max is not None else tracker.height + spread
        low = max(low, 0.0)
        return (min(low, high), max(low, high))

    def pair_offset(self, scanner_key: str, tracker_key: str) -> float:
        """Return the correction of the pair in dB, 0 without one."""
        return self.pair_offsets.get(scanner_key, {}).get(tracker_key, 0.0)

    def room_at(self, x: float, y: float) -> str | None:
        """Return the name of the room at the point.

        Zones win over the rooms they lie in, and of overlapping rooms the one
        drawn last wins, because it covers the others.
        """
        room = self.room_of(x, y)
        return room.name if room is not None else None

    def room_of(self, x: float, y: float) -> Room | None:
        """Return the room at the point, with the same precedence as room_at."""
        ordered = sorted(reversed(self.rooms), key=lambda r: not r.zone)
        return next((r for r in ordered if r.contains(x, y)), None)

    def area_of(self, room_name: str | None) -> str | None:
        """Return the area of Home Assistant of the room with that name."""
        return next(
            (r.area for r in self.rooms if r.name == room_name and r.area is not None), None
        )

    def space_of(self, x: float, y: float) -> Room | None:
        """Return the room with walls (no zone) at the point; the one drawn last wins."""
        return next((r for r in reversed(self.rooms) if not r.zone and r.contains(x, y)), None)

    def _on_opening(self, point: Point, floor: str, shut: Collection[Opening] = ()) -> bool:
        return any(
            math.dist(point, closest_on_segment(point, (o[0], o[1]), (o[2], o[3])))
            <= DOOR_TOLERANCE
            for o in self.openings
            if o[4] == floor and o not in shut
        )

    def walls_between(self, a: Point, b: Point) -> int:
        """Return how many walls the line from a to b crosses, on this plan's rooms.

        A wall is a piece of a room's outline (zones have none) not covered by
        an opening; the wall two rooms share counts once, and the wall right at
        either end, where a scanner is mounted, not at all. Use the plan of
        one level (on_level).
        """
        crossings: list[Point] = []
        for room in self.rooms:
            if room.zone:
                continue
            corners = room.corners
            for i, corner in enumerate(corners):
                hit = segment_intersection(a, b, corner, corners[(i + 1) % len(corners)])
                if hit is None:
                    continue
                point = hit[1]
                if (
                    math.dist(point, a) < WALL_NEAR
                    or math.dist(point, b) < WALL_NEAR
                    or any(math.dist(point, p) < WALL_MERGE for p in crossings)
                    or self._on_opening(point, room.floor)
                ):
                    continue
                crossings.append(point)
        return len(crossings)

    def move(
        self, start: Point, end: Point, target: Point, shut: Collection[Opening] = ()
    ) -> Point:
        """Return where a step from start towards end may go, given the walls.

        A step that stays in its room, or leaves it through an opening, is
        taken. A step through a wall, towards a target at most wall_tolerance
        behind it, is noise: the position slides along the wall, just inside.
        A step towards a target farther behind goes towards the opening of
        the room that lies best on the way to it instead, and through it once
        it is reached; without an opening the position stops before the wall.
        Step by step, as the smoothing goes: a short swing behind the wall
        moves it towards the door only a little.

        walls holds the walls inside a building, exterior_doors those of a
        step that leaves its building (to the outside, an outdoor room or
        another building). The openings in shut are closed doors: walls.
        """
        if (room := self.space_of(*start)) is None:
            return end
        settings = self.settings
        if not settings.walls:
            if not settings.exterior_doors:
                return end
            building = self.building_of(room)
            if building is None or self.building_of(self.space_of(*end)) == building:
                return end
        corners = room.corners
        hits = [
            hit
            for i, a in enumerate(corners)
            if (hit := segment_intersection(start, end, a, corners[(i + 1) % len(corners)]))
            is not None
        ]
        if not hits:
            return end
        t, point = min(hits)
        if self._on_opening(point, room.floor, shut):
            return end
        if not room.contains(*target) and (
            closest_on_outline(corners, *target)[1] <= settings.wall_tolerance
        ):
            return _along_wall(room, end)
        doors = [
            ((o[0] + o[2]) / 2, (o[1] + o[3]) / 2)
            for o in self.openings
            if o[4] == room.floor
            and o not in shut
            and closest_on_outline(corners, (o[0] + o[2]) / 2, (o[1] + o[3]) / 2)[1]
            <= DOOR_TOLERANCE
        ]
        if not doors:
            back = max(t - WALL_STOP / max(math.dist(start, end), 1e-9), 0.0)
            return (start[0] + back * (end[0] - start[0]), start[1] + back * (end[1] - start[1]))
        door = min(doors, key=lambda d: math.dist(start, d) + math.dist(d, target))
        step = math.dist(start, end)
        to_door = math.dist(start, door)
        if to_door <= step:
            # Through: a little past the door, away from where it came from
            dx, dy = door[0] - start[0], door[1] - start[1]
            norm = to_door or 1.0
            return (door[0] + DOOR_STEP * dx / norm, door[1] + DOOR_STEP * dy / norm)
        f = step / to_door
        return (start[0] + f * (door[0] - start[0]), start[1] + f * (door[1] - start[1]))

    def clamp(self, x: float, y: float) -> Point:
        """Move a point outside every room to the closest point of a wall."""
        rooms = self.inside_rooms
        if not rooms or any(r.contains(x, y) for r in rooms):
            return (x, y)
        best: Point = (x, y)
        best_d = float("inf")
        for room in rooms:
            q, d = closest_on_outline(room.corners, x, y)
            if d < best_d:
                best_d = d
                best = q
        return best


def _along_wall(room: Room, end: Point) -> Point:
    """Return the end of a step moved onto the room's wall nearest to it, a little inside: it slides along.

    A step that left the room and came back in through a notch ends inside
    already, and stays there.
    """
    if room.contains(*end):
        return end
    on_wall, distance = closest_on_outline(room.corners, *end)
    # From outside, the way to the wall points inwards; right on it, it stays there
    dx, dy = on_wall[0] - end[0], on_wall[1] - end[1]
    distance = max(distance, 1e-9)
    return (on_wall[0] + WALL_STOP * dx / distance, on_wall[1] + WALL_STOP * dy / distance)


def replace_scanner(plan: Floorplan, scanner: Scanner) -> Floorplan:
    """Return the plan with the scanner of the same key replaced."""
    return replace(
        plan, scanners=tuple(scanner if s.key == scanner.key else s for s in plan.scanners)
    )


def with_calibration(
    plan: Floorplan,
    attenuation: float | None,
    ref_powers: Mapping[str, float],
    rssi_offsets: Mapping[str, float],
    pair_offsets: PairOffsets,
) -> Floorplan:
    """Return the plan with the calibration written in.

    Trackers and scanners that are not named keep their values; the pairs given
    are set, the other pairs stay. Raises LookupError for an unknown key.
    """
    for key in ref_powers:
        if plan.tracker(key) is None:
            raise LookupError(f"no tracker {key}")
    for key in rssi_offsets:
        if plan.scanner(key) is None:
            raise LookupError(f"no scanner {key}")
    for scanner_key, trackers in pair_offsets.items():
        if plan.scanner(scanner_key) is None:
            raise LookupError(f"no scanner {scanner_key}")
        for tracker_key in trackers:
            if plan.tracker(tracker_key) is None:
                raise LookupError(f"no tracker {tracker_key}")
    pairs = {scanner: dict(trackers) for scanner, trackers in plan.pair_offsets.items()}
    for scanner_key, trackers in pair_offsets.items():
        pairs.setdefault(scanner_key, {}).update(trackers)
    return replace(
        plan,
        trackers=tuple(
            replace(t, ref_power=ref_powers[t.key]) if t.key in ref_powers else t
            for t in plan.trackers
        ),
        scanners=tuple(
            replace(s, rssi_offset=rssi_offsets[s.key]) if s.key in rssi_offsets else s
            for s in plan.scanners
        ),
        settings=plan.settings
        if attenuation is None
        else replace(plan.settings, attenuation=attenuation),
        pair_offsets=pairs,
    )


def with_scanner_position(scanner: Scanner, x: float, y: float, z: float | None = None) -> Scanner:
    """Return the scanner moved to x, y and, when given, the height z."""
    return replace(scanner, x=x, y=y, z=scanner.z if z is None else z)


def with_pair_offsets(
    plan: Floorplan, scanner_key: str, trackers: Mapping[str, float | None]
) -> Floorplan:
    """Return the plan with the pairs of the scanner set; None removes a pair."""
    pairs = {scanner: dict(ts) for scanner, ts in plan.pair_offsets.items()}
    mine = pairs.setdefault(scanner_key, {})
    for tracker_key, value in trackers.items():
        if value is None:
            mine.pop(tracker_key, None)
        else:
            mine[tracker_key] = value
    if not mine:
        del pairs[scanner_key]
    return replace(plan, pair_offsets=pairs)


def with_settings(plan: Floorplan, changes: Mapping[str, Any]) -> Floorplan:
    """Return the plan with the settings given changed; raises probatio.Invalid on bad values."""
    merged = {**plan.settings.as_dict(), **changes}
    return replace(plan, settings=Settings.from_dict(SETTINGS_SCHEMA(merged)))
