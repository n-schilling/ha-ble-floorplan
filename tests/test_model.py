"""Validation and round trips of the floor plan model."""

from __future__ import annotations

import math
from typing import Any

import probatio
import pytest

from custom_components.ble_floorplan.model import (
    Floorplan,
    Scanner,
    Tracker,
    mac_address,
    replace_scanner,
    with_calibration,
    with_pair_offsets,
    with_scanner_position,
    with_settings,
)

from . import FLOORPLAN, SCANNER_LIVING, SCANNERS, TAG, make_plan


def test_round_trip() -> None:
    """What goes in comes out, with the defaults filled in and nothing personal added."""
    plan = make_plan()
    data = plan.as_dict()
    assert data["rooms"][0] == {
        "name": "Living room",
        "x": 0.0,
        "y": 0.0,
        "w": 6.0,
        "h": 5.0,
        "zone": False,
        "outdoor": False,
        "label": True,
    }
    assert data["rooms"][2]["points"] == [[0, 5], [6, 5], [6, 9], [2, 9], [2, 8], [0, 8]]
    assert data["rooms"][3]["fs"] == 0.3
    assert data["rooms"][5]["label"] is False
    assert data["openings"][0] == [6, 1, 6, 2.5]
    assert data["scanners"][0] == {
        "key": "living",
        "name": "Living room scanner",
        "source": SCANNER_LIVING,
        "x": 1.0,
        "y": 1.0,
        "z": 0.8,
        "rssi_offset": 0.0,
    }
    assert data["trackers"][0] == {
        "key": "tag",
        "name": "Tag",
        "address": TAG,
        "height": 0.3,
        "ref_power": -60.0,
    }
    assert data["trackers"][1] == {
        "key": "phone",
        "name": "Phone",
        "device_id": "phone-device-id",
        "height": 1.0,
    }
    assert data["settings"] == {
        "attenuation": 3.0,
        "ref_power_default": -55.0,
        "smoothing_seconds": 20.0,
        "min_move": 0.25,
        "max_distance": 15.0,
        "clamp": True,
        "clamp_outdoor": False,
        "max_speed": 1.5,
        "jump_distance": 2.0,
        "jump_confirm_seconds": 3.0,
        "room_hold_seconds": 5.0,
        "room_margin": 0.3,
        "robust_residual": 1.0,
        "walls": True,
        "exterior_doors": True,
        "wall_tolerance": 0.5,
        "closed_doors": False,
        "door_hold_seconds": 60.0,
        "stairs_only": True,
        "floor_margin": 0.5,
        "floor_hold_seconds": 10.0,
        "floor_loss": 10.0,
        "wall_loss": 0.0,
        "away_seconds": 120.0,
        "height_uncertainty": False,
        "height_spread": 0.4,
        "history_days": 0,
        "quality_hours": 24,
    }
    assert Floorplan.from_dict(data) == plan


def test_empty() -> None:
    """An empty dict is an empty plan."""
    plan = Floorplan.from_dict({})
    assert plan == Floorplan()
    assert plan.extent == (0, 0)
    assert plan.room_at(1, 1) is None
    assert plan.scanner("x") is None
    assert plan.tracker("x") is None


def test_lookups() -> None:
    """Scanners and trackers by key, the rooms a tracker may be in."""
    plan = make_plan()
    assert plan.scanner("kitchen") is not None
    assert plan.tracker("phone") is not None
    assert [r.name for r in plan.inside_rooms] == ["Living room", "Kitchen", "Bedroom", "Hall"]
    assert [r.name for r in make_plan(settings={"clamp_outdoor": True}).inside_rooms][
        -1
    ] == "Balcony"
    assert make_plan(settings={"clamp": False}).inside_rooms == ()


def test_room_without_name_is_fine() -> None:
    """A corridor needs no label."""
    plan = make_plan(rooms=[{"x": 0, "y": 0, "w": 1, "h": 1}])
    assert plan.rooms[0].name == ""
    assert plan.room_at(0.5, 0.5) == ""


@pytest.mark.parametrize(
    "bad",
    [
        {"rooms": [{"name": "A", "x": 0, "y": 0, "w": 1}]},
        {
            "rooms": [
                {"name": "A", "x": 0, "y": 0, "w": 1, "h": 1, "points": [[0, 0], [1, 0], [1, 1]]}
            ]
        },
        {"rooms": [{"name": "A", "x": 0, "y": 0, "w": 0, "h": 1}]},
        {"rooms": [{"name": "A", "points": [[0, 0], [1, 0]]}]},
        {"openings": [[0, 0, 1]]},
        {"scanners": [{"key": "a", "name": "A", "source": "nonsense"}]},
        {"scanners": [{"key": "a", "name": "A", "source": "AA:BB:CC:DD:EE:0G"}]},
        {"scanners": [{"key": "Bad Key", "name": "A", "source": SCANNER_LIVING}]},
        {
            "scanners": [
                {"key": "a", "name": "A", "source": SCANNER_LIVING},
                {"key": "a", "name": "B", "source": SCANNER_LIVING},
            ]
        },
        {"trackers": [{"key": "t", "name": "T"}]},
        {"trackers": [{"key": "t", "name": "T", "address": TAG, "device_id": "x"}]},
        {
            "trackers": [
                {"key": "t", "name": "T", "address": TAG},
                {"key": "t", "name": "U", "address": TAG},
            ]
        },
        {"settings": {"attenuation": 0.5}},
        {"settings": {"ref_power_default": 5}},
        {"settings": {"max_distance": 0}},
        {"settings": {"max_speed": -1}},
        {"settings": {"jump_distance": -0.5}},
        {"settings": {"jump_confirm_seconds": -1}},
        {"settings": {"room_hold_seconds": -1}},
        {"settings": {"room_margin": -0.1}},
        {"settings": {"robust_residual": -1}},
        {"settings": {"unknown": 1}},
        {"unknown": 1},
        # Storage would keep NaN and infinity as null, which then no longer loads
        {"settings": {"attenuation": "nan"}},
        {"settings": {"max_distance": math.inf}},
        {"openings": [[0, 0, "inf", 1]]},
        {"rooms": [{"name": "R", "x": 0, "y": 0, "w": math.nan, "h": 1}]},
        {"scanners": [{**SCANNERS[0], "x": "-inf"}]},
    ],
)
def test_invalid(bad: dict[str, Any]) -> None:
    """Bad data is refused as a whole."""
    with pytest.raises(probatio.Invalid):
        Floorplan.from_dict({**FLOORPLAN, **bad})


def test_mac_address() -> None:
    """Addresses are kept upper case, as Home Assistant has them."""
    assert mac_address("aa:bb:cc:dd:ee:01") == SCANNER_LIVING
    with pytest.raises(probatio.Invalid):
        mac_address("AABBCCDDEE01")


def test_move_scanner() -> None:
    """Moving keeps everything but the place, and the height when not given."""
    plan = make_plan()
    scanner = plan.scanner("living")
    assert scanner is not None
    moved = with_scanner_position(scanner, 2.5, 3.5)
    assert (moved.x, moved.y, moved.z, moved.source) == (2.5, 3.5, 0.8, SCANNER_LIVING)
    lifted = with_scanner_position(scanner, 2.5, 3.5, 1.9)
    assert lifted.z == 1.9
    new_plan = replace_scanner(plan, lifted)
    assert new_plan.scanner("living") == lifted
    assert new_plan.scanner("kitchen") == plan.scanner("kitchen")
    assert new_plan.rooms == plan.rooms
    assert isinstance(lifted, Scanner)


def test_pair_offsets_round_trip() -> None:
    """The corrections per pair are stored as a table and looked up with a default of zero."""
    plan = make_plan(pair_offsets={"living": {"tag": -2.5, "phone": 1}})
    assert plan.pair_offset("living", "tag") == -2.5
    assert plan.pair_offset("living", "phone") == 1.0
    assert plan.pair_offset("kitchen", "tag") == 0.0
    assert plan.pair_offset("nowhere", "tag") == 0.0
    data = plan.as_dict()
    assert data["pair_offsets"] == {"living": {"tag": -2.5, "phone": 1.0}}
    assert Floorplan.from_dict(data) == plan
    assert make_plan().as_dict()["pair_offsets"] == {}
    with pytest.raises(probatio.Invalid):
        make_plan(pair_offsets={"living": {"Bad Key": 1}})
    with pytest.raises(probatio.Invalid):
        make_plan(pair_offsets={"living": {"tag": "loud"}})


def test_ref_power() -> None:
    """A tracker's own reference power, else the default."""
    plan = make_plan()
    tag = plan.tracker("tag")
    phone = plan.tracker("phone")
    assert tag is not None and phone is not None
    assert plan.ref_power(tag) == -60.0
    assert plan.ref_power(phone) == -55.0


def test_with_calibration() -> None:
    """Values named are written, others kept, pairs merged; unknown keys are refused."""
    plan = make_plan(pair_offsets={"living": {"tag": -2.0, "phone": 1.0}})
    new = with_calibration(
        plan,
        2.7,
        {"phone": -66.0},
        {"kitchen": -3.0},
        {"living": {"tag": 0.5}, "bedroom": {"phone": 2.0}},
    )
    assert new.settings.attenuation == 2.7
    assert new.settings.max_distance == plan.settings.max_distance
    assert [t.ref_power for t in new.trackers] == [-60.0, -66.0]
    assert [s.rssi_offset for s in new.scanners] == [0.0, -3.0, 0.0]
    assert new.pair_offsets == {"living": {"tag": 0.5, "phone": 1.0}, "bedroom": {"phone": 2.0}}
    assert new.rooms == plan.rooms
    # The plan given is untouched
    assert plan.pair_offsets == {"living": {"tag": -2.0, "phone": 1.0}}
    assert with_calibration(plan, None, {}, {}, {}) == plan
    for args in (
        ({"nope": -1.0}, {}, {}),
        ({}, {"nope": 1.0}, {}),
        ({}, {}, {"nope": {"tag": 1.0}}),
        ({}, {}, {"living": {"nope": 1.0}}),
    ):
        with pytest.raises(LookupError, match="nope"):
            with_calibration(plan, None, *args)


def test_with_pair_offsets_and_settings() -> None:
    """Pairs of one scanner are set or removed; settings change in part."""
    plan = make_plan(pair_offsets={"living": {"tag": 1.0}})
    plan = with_pair_offsets(plan, "living", {"phone": 2.0, "tag": None})
    assert plan.pair_offsets == {"living": {"phone": 2.0}}
    plan = with_pair_offsets(plan, "living", {"phone": None})
    assert plan.pair_offsets == {}
    plan = with_pair_offsets(plan, "kitchen", {"tag": -1.0})
    assert plan.pair_offsets == {"kitchen": {"tag": -1.0}}
    changed = with_settings(plan, {"max_distance": 9})
    assert changed.settings.max_distance == 9.0
    assert changed.settings.attenuation == 3.0
    assert changed.pair_offsets == plan.pair_offsets
    with pytest.raises(probatio.Invalid):
        with_settings(plan, {"max_distance": 0})


def test_door_with_a_contact_sensor() -> None:
    """A door names its contact sensor in a mapping; the walls stay as for any opening."""
    door = {"line": [6, 1, 6, 2.5], "door": "binary_sensor.kitchen_door"}
    plan = make_plan(openings=[door, *FLOORPLAN["openings"][1:]])
    assert plan.openings[0] == (
        6, 1, 6, 2.5, "", "binary_sensor.kitchen_door", "", "start", "left"
    )  # fmt: skip
    assert plan.openings[1][5:] == ("", "", "start", "left")
    data = plan.as_dict()
    assert data["openings"][0] == door
    assert data["openings"][1] == FLOORPLAN["openings"][1]
    assert Floorplan.from_dict(data) == plan
    assert plan.walls_between((5, 1.75), (7, 1.75)) == make_plan().walls_between(
        (5, 1.75), (7, 1.75)
    )


def test_kind_of_opening() -> None:
    """An opening tells its kind and how it opens; the defaults are left out when stored."""
    sliding = {"line": [6, 1, 6, 2.5], "kind": "sliding", "hinge": "end", "side": "right"}
    swing = {"line": [3, 5, 4, 5], "kind": "swing", "door": "binary_sensor.bedroom_door"}
    plan = make_plan(openings=[sliding, swing, {"line": [6, 6, 6, 7]}])
    assert plan.openings[0][5:] == ("", "sliding", "end", "right")
    assert plan.openings[1][5:] == ("binary_sensor.bedroom_door", "swing", "start", "left")
    data = plan.as_dict()["openings"]
    assert data == [sliding, swing, [6, 6, 6, 7]]
    assert Floorplan.from_dict(plan.as_dict()) == plan


@pytest.mark.parametrize(
    "opening",
    [
        {"line": [6, 1, 6, 2.5], "door": "light.kitchen"},
        {"line": [6, 1, 6, 2.5], "kind": "revolving"},
        {"line": [6, 1, 6, 2.5], "hinge": "middle"},
        {"line": [6, 1, 6, 2.5], "side": "up"},
        {"door": "binary_sensor.kitchen_door"},
        {"line": [6, 1, 6], "door": "binary_sensor.kitchen_door"},
        {"line": [6, 1, 6, 2.5], "door": "binary_sensor.kitchen_door", "width": 1},
    ],
)
def test_invalid_door(opening: dict[str, Any]) -> None:
    """A door's sensor is a binary sensor, its line four numbers, its kind and sides known."""
    with pytest.raises(probatio.Invalid):
        make_plan(openings=[opening])


def test_move_through_walls_only_at_openings() -> None:
    """A step stays in its room, leaves through a door, heads for a door, or stops at a wall."""
    plan = make_plan()
    # Inside the living room: as is
    assert plan.move((1, 1), (2, 2), (2, 2)) == (2, 2)
    # Through the living room/kitchen door (x 6, y 1-2.5): as is
    assert plan.move((5.5, 1.5), (6.5, 1.5), (7, 1.5)) == (6.5, 1.5)
    # Through the wall below the door: towards the door instead, as far as the step
    x, y = plan.move((5.5, 4.0), (6.5, 4.0), (7.0, 4.0))
    door = (6.0, 1.75)
    assert math.dist((x, y), (5.5, 4.0)) == pytest.approx(1.0)
    assert math.dist((x, y), door) < math.dist((5.5, 4.0), door)
    # The door within reach: through it, a little past
    x, y = plan.move((5.9, 2.7), (6.9, 3.5), (7.0, 4.0))
    assert math.dist((x, y), door) == pytest.approx(0.2)
    kitchen = plan.space_of(x, y)
    assert x > 6 and kitchen is not None and kitchen.name == "Kitchen"
    # Leaving from the door itself: the crossing is the door, so the step is taken
    assert plan.move((6.0, 1.75), (7.0, 4.0), (7.0, 4.0)) == (7.0, 4.0)
    # Of two doors the one on the way: living room to bedroom goes through (3.5, 5)
    x, y = plan.move((1.0, 4.0), (1.0, 6.0), (1.0, 7.0))
    assert math.dist((x, y), (1.0, 4.0)) == pytest.approx(2.0)
    assert math.dist((x, y), (3.5, 5.0)) == pytest.approx(math.dist((1.0, 4.0), (3.5, 5.0)) - 2.0)
    # No door at all: stopped 0.1 m before the wall
    closed = make_plan(openings=[])
    assert closed.move((5.0, 4.0), (7.0, 4.0), (7.0, 4.0)) == pytest.approx((5.9, 4.0))
    assert closed.move((5.95, 4.0), (7.0, 4.0), (7.0, 4.0)) == pytest.approx((5.95, 4.0))
    # Walls off, or a start outside every room: as is
    assert make_plan(settings={"walls": False, "exterior_doors": False}).move(
        (5.5, 4), (6.5, 4), (7, 4)
    ) == (6.5, 4)
    assert plan.move((12, 12), (5, 5), (5, 5)) == (5, 5)
    # Zones are no walls: the dining zone is crossed freely
    assert plan.move((2, 1), (4, 1), (4, 1)) == (4, 1)


def test_closed_door_is_a_wall() -> None:
    """A step does not pass a shut door: it heads for another door, or stops before the wall."""
    plan = make_plan()
    kitchen_door = plan.openings[0]
    # Through the kitchen door, shut: towards the bedroom door instead
    x, y = plan.move((5.5, 1.5), (6.5, 1.5), (7.0, 1.5), {kitchen_door})
    assert x < 6
    assert math.dist((x, y), (3.5, 5.0)) < math.dist((5.5, 1.5), (3.5, 5.0))
    # Every door of the room shut: stopped 0.1 m before the wall
    shut = set(plan.openings)
    assert plan.move((5.0, 1.5), (7.0, 1.5), (7.0, 1.5), shut) == pytest.approx((5.9, 1.5))
    # The other doors stay open
    assert plan.move((5.5, 1.5), (6.5, 1.5), (7.0, 1.5), {plan.openings[1]}) == (6.5, 1.5)


def test_wall_tolerance() -> None:
    """A target at most wall_tolerance behind a wall is noise: the step slides along it, just inside."""
    plan = make_plan()
    assert plan.settings.wall_tolerance == 0.5
    # 0.3 m behind the wall below the door: back onto it, 0.1 m inside
    assert plan.move((5.5, 4.0), (6.3, 4.0), (6.3, 4.0)) == pytest.approx((5.9, 4.0))
    # Along the wall
    assert plan.move((5.8, 3.5), (6.2, 4.2), (6.2, 4.2)) == pytest.approx((5.9, 4.2))
    # Farther behind: towards the door, as without
    x, y = plan.move((5.5, 4.0), (6.3, 4.0), (6.8, 4.0))
    assert math.dist((x, y), (6.0, 1.75)) < math.dist((5.5, 4.0), (6.0, 1.75))
    # Off: towards the door already 0.3 m behind
    strict = make_plan(settings={"height_uncertainty": False, "wall_tolerance": 0})
    x, y = strict.move((5.5, 4.0), (6.3, 4.0), (6.3, 4.0))
    assert math.dist((x, y), (5.5, 4.0)) == pytest.approx(0.8)
    assert x < 6
    # Out through the bedroom's notch and back in: where it ends, inside
    assert plan.move((1.0, 7.9), (2.5, 8.5), (1.5, 8.3)) == (2.5, 8.5)


def test_height_range() -> None:
    """A tracker's heights: its own range, else its height ∓ height_spread, not below the floor; none when off."""
    plan = make_plan(settings={})
    tag = Tracker("tag", "Tag", address=TAG, height=0.3)
    assert plan.settings.height_uncertainty
    assert plan.height_range(tag) == pytest.approx((0.0, 0.7))
    phone = Tracker("phone", "Phone", address=TAG, height=1.0)
    assert plan.height_range(phone) == pytest.approx((0.6, 1.4))
    wide = make_plan(settings={"height_spread": 0.0})
    assert wide.height_range(phone) == (1.0, 1.0)
    own = Tracker("phone", "Phone", address=TAG, height=1.0, height_min=0.5, height_max=1.3)
    assert plan.height_range(own) == (0.5, 1.3)
    assert plan.height_range(Tracker("t", "T", address=TAG, height=1.0, height_max=2.0)) == (
        pytest.approx(0.6),
        2.0,
    )
    # An own top below the spread's bottom: the range is turned round
    low = Tracker("t", "T", address=TAG, height=1.0, height_max=0.2)
    assert plan.height_range(low) == (0.2, pytest.approx(0.6))
    assert make_plan().height_range(own) is None
    # Stored only when set
    assert own.as_dict()["height_min"] == 0.5
    assert "height_min" not in phone.as_dict()
    data = {**FLOORPLAN, "trackers": [{**own.as_dict(), "height_min": 1.5}]}
    with pytest.raises(probatio.Invalid, match="height_min"):
        Floorplan.from_dict(data)


def test_walls_between() -> None:
    """Walls on the way: not at an opening, a shared wall once, none at either end, zones none."""
    plan = make_plan()
    # In one room, and through the living room/kitchen door
    assert plan.walls_between((1, 1), (5, 4)) == 0
    assert plan.walls_between((5, 1.75), (7, 1.75)) == 0
    # Below the door: the wall the two rooms share counts once
    assert plan.walls_between((5, 4), (7, 4)) == 1
    # Kitchen to the bedroom: two walls; through the door, one
    assert plan.walls_between((8, 4), (1, 6)) == 2
    assert plan.walls_between((8, 1), (1, 6)) == 1
    # A scanner on the wall itself: its own wall does not count
    assert plan.walls_between((6.0, 4.0), (7, 4)) == 0
    assert plan.walls_between((5, 4), (5.99, 4.0)) == 0
    # The dining zone is no wall
    assert plan.walls_between((1, 1), (5, 1)) == 0
