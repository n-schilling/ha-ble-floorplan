"""The WebSocket commands."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import timedelta
import math
from typing import Any
from unittest.mock import ANY, patch

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed
from pytest_homeassistant.typing import WebSocketGenerator

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr

from custom_components.ble_floorplan.const import (
    DOMAIN,
    WS_CALIBRATION_ACCURACY,
    WS_CALIBRATION_APPLY,
    WS_CALIBRATION_CLEAR,
    WS_CALIBRATION_DELETE,
    WS_CALIBRATION_DELETE_STALE,
    WS_CALIBRATION_FIT,
    WS_CALIBRATION_LIST,
    WS_CALIBRATION_SOLVE,
    WS_CALIBRATION_START,
    WS_CALIBRATION_STOP,
    WS_GET_FLOORPLAN,
    WS_HISTORY,
    WS_SET_FLOORPLAN,
    WS_SET_SCANNER,
    WS_SET_SETTINGS,
    WS_SET_TRACKER,
    WS_SUBSCRIBE,
)

from . import (
    FLOORPLAN,
    SCANNER_LIVING,
    TAG,
    FakeScanner,
    make_plan,
    rssi_exact,
    scanner_device,
    synthetic_run,
)
from .conftest import ScannerDevices

CATALOG_MESSAGES: list[dict[str, Any]] = [
    {"type": "ble_floorplan/candidates"},
    {"type": "ble_floorplan/add_scanner", "source": "AA:BB:CC:DD:EE:04"},
    {"type": "ble_floorplan/add_tracker", "address": "AA:BB:CC:DD:EE:30", "name": "Keys"},
    {"type": "ble_floorplan/remove_scanner", "key": "living"},
    {"type": "ble_floorplan/remove_tracker", "key": "tag"},
    {"type": "ble_floorplan/get_layout"},
    {"type": "ble_floorplan/set_layout", "yaml": ""},
]

CALIBRATION_MESSAGES: list[dict[str, Any]] = [
    {"type": WS_CALIBRATION_START, "tracker": "tag", "x": 1, "y": 1},
    {"type": WS_CALIBRATION_STOP},
    {"type": WS_CALIBRATION_LIST},
    {"type": WS_CALIBRATION_DELETE, "run_id": "x"},
    {"type": WS_CALIBRATION_CLEAR},
    {"type": WS_CALIBRATION_DELETE_STALE},
    {"type": WS_CALIBRATION_SOLVE},
    {"type": WS_CALIBRATION_ACCURACY},
    {"type": WS_CALIBRATION_APPLY, "trackers": {"tag": -50}},
    {"type": WS_CALIBRATION_FIT, "tracker": "tag"},
]


async def test_get_floorplan(
    hass: HomeAssistant, entry: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    """The plan and the positions."""
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": WS_GET_FLOORPLAN})
    msg = await client.receive_json()
    assert msg["success"]
    assert msg["result"]["floorplan"] == make_plan().as_dict()
    assert msg["result"]["positions"]["tag"]["x"] is None
    assert set(msg["result"]["positions"]) == {"tag", "phone"}


async def test_not_loaded(
    hass: HomeAssistant, entry: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    """Every command answers not_loaded once the entry is unloaded."""
    client = await hass_ws_client(hass)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    for message in (
        {"type": WS_GET_FLOORPLAN},
        {"type": WS_SUBSCRIBE},
        {"type": WS_SET_SCANNER, "key": "living", "x": 1, "y": 1},
        {"type": WS_SET_TRACKER, "key": "tag", "height": 1},
        {"type": WS_SET_SETTINGS, "settings": {}},
        {"type": WS_SET_FLOORPLAN, "floorplan": {}},
        *CALIBRATION_MESSAGES,
        *CATALOG_MESSAGES,
        {"type": WS_HISTORY, "day": "2026-10-26"},
        {"type": "ble_floorplan/scanner_quality"},
        {"type": "ble_floorplan/ignore", "item": "scanner:AA:BB:CC:DD:EE:04"},
    ):
        await client.send_json_auto_id(message)
        msg = await client.receive_json()
        assert not msg["success"], message
        assert msg["error"]["code"] == "not_loaded"


async def test_subscribe(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    scanner_devices: ScannerDevices,
    scanners: dict[str, FakeScanner],
    clock: Callable[[float], None],
) -> None:
    """A snapshot first, then positions on every refresh and the plan on every save."""
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": WS_SUBSCRIBE})
    msg = await client.receive_json()
    assert msg["success"]
    subscription = msg["id"]
    msg = await client.receive_json()
    assert msg["type"] == "event"
    assert msg["event"]["floorplan"]["scanners"][0]["key"] == "living"
    assert msg["event"]["positions"]["tag"]["room"] is None

    scanner_devices[TAG] = [
        scanner_device(scanners["living"], TAG, rssi_exact(1.0, -60, 0.8, 0.3), 1000.0)  # type: ignore[arg-type]
    ]
    clock(1001.0)
    await entry.runtime_data.coordinator.async_refresh()
    msg = await client.receive_json()
    assert msg["event"]["positions"]["tag"]["room"] == "Living room"
    assert msg["event"]["positions"]["tag"]["readings"]["living"]["used"]
    assert "floorplan" not in msg["event"]

    await entry.runtime_data.store.async_save(make_plan(settings={"max_distance": 9}))
    msg = await client.receive_json()
    assert msg["event"]["floorplan"]["settings"]["max_distance"] == 9.0
    assert "positions" not in msg["event"]

    await client.send_json_auto_id({"type": "unsubscribe_events", "subscription": subscription})
    msg = await client.receive_json()
    assert msg["success"]
    # No listeners left: a save reaches nobody
    await entry.runtime_data.store.async_save(make_plan())
    await client.send_json_auto_id({"type": WS_GET_FLOORPLAN})
    msg = await client.receive_json()
    assert msg["success"]


async def test_subscribe_tells_silent_scanners(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    scanners: dict[str, FakeScanner],
    freezer: FrozenDateTimeFactory,
) -> None:
    """The snapshot names the silent scanners; a change is sent when it is seen, nothing else."""
    scanners["kitchen"].idle = 300.0
    current = [scanners["living"], scanners["kitchen"]]
    with patch(
        "custom_components.ble_floorplan.catalog.async_current_scanners",
        side_effect=lambda hass: list(current),
    ):
        client = await hass_ws_client(hass)
        await client.send_json_auto_id({"type": WS_GET_FLOORPLAN})
        msg = await client.receive_json()
        # Silent for 5 minutes, and gone from Home Assistant
        assert msg["result"]["offline"] == ["kitchen", "bedroom"]

        await client.send_json_auto_id({"type": WS_SUBSCRIBE})
        assert (await client.receive_json())["success"]
        msg = await client.receive_json()
        assert msg["event"]["offline"] == ["kitchen", "bedroom"]

        scanners["kitchen"].idle = 2.0
        current.append(scanners["bedroom"])
        scanners["living"].idle = 61.0
        freezer.tick(timedelta(seconds=10))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        msg = await client.receive_json()
        assert msg["event"] == {"offline": ["living"]}

        # No change, no event: the next one is the plan
        freezer.tick(timedelta(seconds=10))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        await entry.runtime_data.store.async_save(make_plan(settings={"max_distance": 9}))
        msg = await client.receive_json()
        # An admin gets the calibration along: its guide follows the plan
        assert set(msg["event"]) == {"floorplan", "offline", "calibration"}
        assert msg["event"]["offline"] == ["living"]


async def test_set_scanner(
    hass: HomeAssistant, entry: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    """Move, lift, and an unknown key."""
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": WS_SET_SCANNER, "key": "living", "x": 2.5, "y": 3})
    msg = await client.receive_json()
    assert msg["success"]
    assert msg["result"] == {
        "key": "living",
        "name": "Living room scanner",
        "source": SCANNER_LIVING,
        "x": 2.5,
        "y": 3.0,
        "z": 0.8,
        "rssi_offset": 0.0,
        "pair_offsets": {},
    }
    living = entry.runtime_data.store.plan.scanner("living")
    assert living is not None and (living.x, living.y, living.z) == (2.5, 3.0, 0.8)

    await client.send_json_auto_id(
        {"type": WS_SET_SCANNER, "key": "living", "x": 2.5, "y": 3, "z": 1.7}
    )
    msg = await client.receive_json()
    assert msg["success"]
    assert msg["result"]["z"] == 1.7

    await client.send_json_auto_id({"type": WS_SET_SCANNER, "key": "nope", "x": 1, "y": 1})
    msg = await client.receive_json()
    assert not msg["success"]
    assert msg["error"]["code"] == "not_found"

    # Offset and pairs alone: the position stays
    await client.send_json_auto_id(
        {
            "type": WS_SET_SCANNER,
            "key": "living",
            "rssi_offset": -2.5,
            "pair_offsets": {"tag": 1.5, "phone": -1},
        }
    )
    msg = await client.receive_json()
    assert msg["success"], msg
    assert msg["result"]["x"] == 2.5
    assert msg["result"]["rssi_offset"] == -2.5
    assert msg["result"]["pair_offsets"] == {"tag": 1.5, "phone": -1.0}
    plan = entry.runtime_data.store.plan
    assert plan.pair_offset("living", "tag") == 1.5
    # A pair set to null is removed; an unknown tracker is refused
    await client.send_json_auto_id(
        {"type": WS_SET_SCANNER, "key": "living", "pair_offsets": {"tag": None}}
    )
    msg = await client.receive_json()
    assert msg["result"]["pair_offsets"] == {"phone": -1.0}
    await client.send_json_auto_id(
        {"type": WS_SET_SCANNER, "key": "living", "pair_offsets": {"nope": 1}}
    )
    msg = await client.receive_json()
    assert not msg["success"]
    assert msg["error"] == {"code": "not_found", "message": "no tracker nope"}
    assert entry.runtime_data.store.plan.pair_offsets == {"living": {"phone": -1.0}}


async def test_set_tracker(
    hass: HomeAssistant, entry: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    """Height, reference power (null for the default) and the pairs of a tracker; no reload."""
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {
            "type": WS_SET_TRACKER,
            "key": "tag",
            "height": 0.9,
            "ref_power": -58,
            "pair_offsets": {"living": 2, "kitchen": -3},
        }
    )
    msg = await client.receive_json()
    assert msg["success"], msg
    assert msg["result"] == {
        "key": "tag",
        "name": "Tag",
        "address": TAG,
        "height": 0.9,
        "ref_power": -58.0,
        "pair_offsets": {"living": 2.0, "kitchen": -3.0},
    }
    plan = entry.runtime_data.store.plan
    tag = plan.tracker("tag")
    assert tag is not None and tag.height == 0.9 and tag.ref_power == -58.0
    assert plan.pair_offsets == {"living": {"tag": 2.0}, "kitchen": {"tag": -3.0}}
    await hass.async_block_till_done()
    assert hass.states.get("sensor.tag_room") is not None

    await client.send_json_auto_id(
        {"type": WS_SET_TRACKER, "key": "tag", "ref_power": None, "pair_offsets": {"kitchen": None}}
    )
    msg = await client.receive_json()
    assert msg["success"]
    assert "ref_power" not in msg["result"]
    assert msg["result"]["pair_offsets"] == {"living": 2.0}
    assert entry.runtime_data.store.plan.pair_offsets == {"living": {"tag": 2.0}}

    await client.send_json_auto_id({"type": WS_SET_TRACKER, "key": "nope", "height": 1})
    msg = await client.receive_json()
    assert msg["error"]["code"] == "not_found"
    await client.send_json_auto_id(
        {"type": WS_SET_TRACKER, "key": "tag", "pair_offsets": {"nope": 1}}
    )
    msg = await client.receive_json()
    assert msg["error"] == {"code": "not_found", "message": "no scanner nope"}

    # Its own range of heights, back to the default with null; never upside down
    await client.send_json_auto_id(
        {"type": WS_SET_TRACKER, "key": "tag", "height_min": 0.5, "height_max": 1.3}
    )
    msg = await client.receive_json()
    assert msg["success"], msg
    assert (msg["result"]["height_min"], msg["result"]["height_max"]) == (0.5, 1.3)
    await client.send_json_auto_id({"type": WS_SET_TRACKER, "key": "tag", "height_min": 2})
    msg = await client.receive_json()
    assert msg["error"]["code"] == "invalid_format"
    await client.send_json_auto_id({"type": WS_SET_TRACKER, "key": "tag", "height_max": None})
    msg = await client.receive_json()
    assert "height_max" not in msg["result"]
    tag = entry.runtime_data.store.plan.tracker("tag")
    assert tag is not None and (tag.height_min, tag.height_max) == (0.5, None)


async def test_set_settings(
    hass: HomeAssistant, entry: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    """Part of the settings changes, the rest stays; bad values are refused as a whole."""
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {"type": WS_SET_SETTINGS, "settings": {"room_margin": 0.6, "max_speed": 0}}
    )
    msg = await client.receive_json()
    assert msg["success"], msg
    assert msg["result"]["room_margin"] == 0.6
    assert msg["result"]["max_speed"] == 0.0
    assert msg["result"]["attenuation"] == 3.0
    settings = entry.runtime_data.store.plan.settings
    assert (settings.room_margin, settings.max_speed, settings.smoothing_seconds) == (
        0.6,
        0.0,
        20.0,
    )

    await client.send_json_auto_id(
        {"type": WS_SET_SETTINGS, "settings": {"attenuation": 9, "room_margin": 1}}
    )
    msg = await client.receive_json()
    assert not msg["success"]
    assert msg["error"]["code"] == "invalid_format"
    assert entry.runtime_data.store.plan.settings.room_margin == 0.6
    await client.send_json_auto_id({"type": WS_SET_SETTINGS, "settings": {"nope": 1}})
    msg = await client.receive_json()
    assert msg["error"]["code"] == "invalid_format"


async def test_set_floorplan(
    hass: HomeAssistant, entry: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    """A new plan is stored and the entry reloaded, so a new tracker gets its sensors."""
    client = await hass_ws_client(hass)
    plan = {
        **FLOORPLAN,
        "trackers": [{"key": "keys", "name": "Keys", "address": "AA:BB:CC:DD:EE:30"}],
    }
    await client.send_json_auto_id({"type": WS_SET_FLOORPLAN, "floorplan": plan})
    msg = await client.receive_json()
    assert msg["success"]
    assert msg["result"]["trackers"] == [
        {"key": "keys", "name": "Keys", "address": "AA:BB:CC:DD:EE:30", "height": 0.0}
    ]
    await hass.async_block_till_done()
    assert hass.states.get("sensor.keys_room") is not None
    assert hass.states.get("sensor.tag_room") is None

    await client.send_json_auto_id(
        {"type": WS_SET_FLOORPLAN, "floorplan": {"rooms": [{"name": "A"}]}}
    )
    msg = await client.receive_json()
    assert not msg["success"]
    assert msg["error"]["code"] == "invalid_format"
    assert "room" in msg["error"]["message"]


@pytest.mark.parametrize(
    "message",
    [
        {"type": WS_SET_SCANNER, "key": "living", "x": 1, "y": 1},
        {"type": WS_SET_TRACKER, "key": "tag", "height": 1},
        {"type": WS_SET_SETTINGS, "settings": {}},
        {"type": WS_SET_FLOORPLAN, "floorplan": {}},
        *CALIBRATION_MESSAGES,
        *CATALOG_MESSAGES,
        {"type": WS_HISTORY, "day": "2026-10-26"},
    ],
)
async def test_admin_only(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    hass_read_only_access_token: str,
    message: dict[str, Any],
) -> None:
    """Changing the plan needs an administrator."""
    client = await hass_ws_client(hass, hass_read_only_access_token)
    await client.send_json_auto_id(message)
    msg = await client.receive_json()
    assert not msg["success"]
    assert msg["error"]["code"] == "unauthorized"


async def test_calibration_start_and_stop(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    clock: Callable[[float], None],
) -> None:
    """One run at a time, at the tracker's height unless given; stop ends it."""
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": WS_CALIBRATION_STOP})
    msg = await client.receive_json()
    assert not msg["success"]
    assert msg["error"]["code"] == "no_calibration"

    await client.send_json_auto_id(
        {"type": WS_CALIBRATION_START, "tracker": "nope", "x": 1, "y": 1}
    )
    msg = await client.receive_json()
    assert not msg["success"]
    assert msg["error"]["code"] == "not_found"

    clock(1000.0)
    await client.send_json_auto_id({"type": WS_CALIBRATION_START, "tracker": "tag", "x": 2, "y": 3})
    msg = await client.receive_json()
    assert msg["success"], msg
    run = msg["result"]
    assert run["running"]
    assert (run["tracker"], run["x"], run["y"], run["height"]) == ("tag", 2.0, 3.0, 0.3)
    assert run["duration"] is None
    assert run["counts"] == {}
    assert entry.runtime_data.calibration.active is not None

    await client.send_json_auto_id({"type": WS_CALIBRATION_START, "tracker": "tag", "x": 1, "y": 1})
    msg = await client.receive_json()
    assert not msg["success"]
    assert msg["error"]["code"] == "calibration_running"

    clock(1090.0)
    await client.send_json_auto_id({"type": WS_CALIBRATION_STOP})
    msg = await client.receive_json()
    assert msg["success"]
    assert msg["result"]["id"] == run["id"]
    assert msg["result"]["duration"] == 90.0
    assert not msg["result"]["running"]

    await client.send_json_auto_id(
        {"type": WS_CALIBRATION_START, "tracker": "phone", "x": 1, "y": 1, "height": 1.4}
    )
    msg = await client.receive_json()
    assert msg["success"]
    assert msg["result"]["height"] == 1.4


async def test_calibration_list_and_delete(
    hass: HomeAssistant, entry: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    """Summaries by default, the samples on request; delete needs an existing run."""
    client = await hass_ws_client(hass)
    calibration = entry.runtime_data.calibration
    run = await calibration.async_start("tag", 2.0, 2.0, 0.3, 1000.0)
    calibration.add_sample("living", 1001.0, -60)
    await calibration.async_stop(1010.0)
    active = await calibration.async_start("phone", 5.0, 5.0, 1.0, 1020.0)

    await client.send_json_auto_id({"type": WS_CALIBRATION_LIST})
    msg = await client.receive_json()
    assert msg["success"]
    assert msg["result"]["active"] == active.id
    assert [r["id"] for r in msg["result"]["runs"]] == [run.id, active.id]
    assert msg["result"]["runs"][0]["counts"] == {"living": 1}
    assert "samples" not in msg["result"]["runs"][0]

    await client.send_json_auto_id({"type": WS_CALIBRATION_LIST, "samples": True})
    msg = await client.receive_json()
    assert msg["result"]["runs"][0]["samples"] == {"living": [[1.0, -60]]}

    await client.send_json_auto_id({"type": WS_CALIBRATION_DELETE, "run_id": "nope"})
    msg = await client.receive_json()
    assert not msg["success"]
    assert msg["error"]["code"] == "not_found"

    await client.send_json_auto_id({"type": WS_CALIBRATION_DELETE, "run_id": active.id})
    msg = await client.receive_json()
    assert msg["success"], msg
    assert msg["result"] == {"active": None, "runs": [run.summary()], "fit": None, "guide": ANY}
    assert calibration.active is None


async def test_calibration_solve(
    hass: HomeAssistant, entry: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    """The proposal from the finished runs; an error when they do not determine anything."""
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": WS_CALIBRATION_SOLVE})
    msg = await client.receive_json()
    assert not msg["success"]
    assert msg["error"]["code"] == "calibration_failed"
    assert "no finished run" in msg["error"]["message"]

    plan = entry.runtime_data.store.plan
    offsets = {"living": 1.0, "kitchen": -1.0, "bedroom": 0.0}
    entry.runtime_data.calibration.runs.extend(
        [
            synthetic_run(plan, "r1", "tag", 2.0, 2.0, -58.0, offsets, 2.8),
            synthetic_run(plan, "r2", "tag", 7.0, 3.0, -58.0, offsets, 2.8),
        ]
    )
    await client.send_json_auto_id({"type": WS_CALIBRATION_SOLVE})
    msg = await client.receive_json()
    assert msg["success"], msg
    assert msg["result"]["attenuation"] is None
    assert msg["result"]["trackers"]["tag"]["runs"] == 2
    assert msg["result"]["rms"]["new"] > 0

    await client.send_json_auto_id({"type": WS_CALIBRATION_SOLVE, "attenuation": True})
    msg = await client.receive_json()
    assert msg["success"]
    assert msg["result"]["attenuation"] == {"old": 3.0, "new": 2.8}
    assert msg["result"]["trackers"]["tag"]["new"] == -58.0
    assert msg["result"]["scanners"]["living"]["new"] == 1.0
    assert msg["result"]["rms"]["new"] == 0.0
    # Nothing was written
    assert entry.runtime_data.store.plan == plan
    await client.send_json_auto_id({"type": WS_CALIBRATION_SOLVE, "walls": True})
    msg = await client.receive_json()
    assert msg["success"], msg
    assert msg["result"]["wall_loss"] == {"old": 0.0, "new": 0.0}

    await client.send_json_auto_id({"type": WS_CALIBRATION_ACCURACY})
    msg = await client.receive_json()
    assert msg["success"], msg
    assert set(msg["result"]["runs"]) == {"r1", "r2"}
    assert msg["result"]["independent"] == 2


async def test_calibration_apply(
    hass: HomeAssistant, entry: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    """Apply writes the values into the plan and reloads; not while a run goes; known keys only."""
    client = await hass_ws_client(hass)
    calibration = entry.runtime_data.calibration
    await calibration.async_start("tag", 2.0, 2.0, 0.3, 1000.0)
    await client.send_json_auto_id({"type": WS_CALIBRATION_APPLY, "trackers": {"tag": -58}})
    msg = await client.receive_json()
    assert not msg["success"]
    assert msg["error"]["code"] == "calibration_running"
    await calibration.async_stop(1010.0)

    await client.send_json_auto_id({"type": WS_CALIBRATION_APPLY, "scanners": {"nope": 1}})
    msg = await client.receive_json()
    assert not msg["success"]
    assert msg["error"] == {"code": "not_found", "message": "no scanner nope"}
    assert entry.runtime_data.store.plan == make_plan()

    await client.send_json_auto_id(
        {
            "type": WS_CALIBRATION_APPLY,
            "attenuation": 2.8,
            "wall_loss": 4.5,
            "trackers": {"tag": -58},
            "scanners": {"living": 1, "kitchen": -1},
            "pairs": {"kitchen": {"tag": 2.5}},
        }
    )
    msg = await client.receive_json()
    assert msg["success"], msg
    assert msg["result"]["settings"]["attenuation"] == 2.8
    assert msg["result"]["trackers"][0]["ref_power"] == -58.0
    assert msg["result"]["scanners"][1]["rssi_offset"] == -1.0
    assert msg["result"]["pair_offsets"] == {"kitchen": {"tag": 2.5}}
    await hass.async_block_till_done()
    plan = entry.runtime_data.store.plan
    assert plan.pair_offset("kitchen", "tag") == 2.5
    assert plan.settings.attenuation == 2.8
    assert plan.settings.wall_loss == 4.5
    assert hass.states.get("sensor.tag_room") is not None
    # The runs survived the reload
    assert len(entry.runtime_data.calibration.runs) == 1


async def test_subscribe_calibration(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    scanner_devices: ScannerDevices,
    scanners: dict[str, FakeScanner],
    clock: Callable[[float], None],
) -> None:
    """The runs are in the snapshot, sent on every change, and with the positions while one goes."""
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": WS_SUBSCRIBE})
    msg = await client.receive_json()
    assert msg["success"]
    msg = await client.receive_json()
    assert msg["event"]["calibration"] == {"active": None, "runs": [], "guide": ANY}

    clock(1000.0)
    run = await entry.runtime_data.coordinator.async_start_calibration("tag", 2.0, 2.0, 0.3)
    msg = await client.receive_json()
    assert msg["event"] == {
        "calibration": {
            "active": run.id,
            "runs": [run.summary()],
            "progress": {
                "elapsed": 0.0,
                "auto_stop": False,
                "max_seconds": None,
                "target": 30,
                "scanners": {},
            },
            "guide": ANY,
        }
    }

    scanner_devices[TAG] = [scanner_device(scanners["living"], TAG, -60, 1001.0)]
    clock(1002.0)
    await entry.runtime_data.coordinator.async_refresh()
    # The run's progress comes with every refresh, before the positions
    msg = await client.receive_json()
    assert msg["event"]["calibration"]["runs"][0]["counts"] == {"living": 1}
    assert msg["event"]["calibration"]["progress"]["elapsed"] == 2.0
    msg = await client.receive_json()
    assert msg["event"]["positions"]["tag"]["room"] == "Living room"

    await entry.runtime_data.coordinator.async_stop_calibration()
    msg = await client.receive_json()
    assert msg["event"]["calibration"]["active"] is None
    assert msg["event"]["calibration"]["runs"][0]["duration"] == 2.0
    # The page learns what the stop saved: one run, so the tracker's values
    assert msg["event"]["calibration"]["stopped"]["run"] == run.id
    assert msg["event"]["calibration"]["stopped"]["auto"] is False

    scanner_devices[TAG] = [scanner_device(scanners["living"], TAG, -61, 1003.0)]
    clock(1004.0)
    await entry.runtime_data.coordinator.async_refresh()
    msg = await client.receive_json()
    assert "calibration" not in msg["event"]
    assert "positions" in msg["event"]


async def test_other_users_see_what_the_card_draws(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    hass_read_only_access_token: str,
    scanner_devices: ScannerDevices,
    scanners: dict[str, FakeScanner],
    clock: Callable[[float], None],
) -> None:
    """No addresses, device ids, sources, corrections or runs for users who are no administrators."""
    plan = make_plan()
    card_plan = {
        "rooms": [r.as_dict() for r in plan.rooms],
        "openings": plan.as_dict()["openings"],
        "scanners": [
            {"key": s.key, "name": s.name, "x": s.x, "y": s.y, "z": s.z} for s in plan.scanners
        ],
        "trackers": [{"key": t.key, "name": t.name} for t in plan.trackers],
    }
    client = await hass_ws_client(hass, hass_read_only_access_token)
    await client.send_json_auto_id({"type": WS_GET_FLOORPLAN})
    msg = await client.receive_json()
    assert msg["result"]["floorplan"] == card_plan
    assert "calibration" not in msg["result"]
    assert set(msg["result"]["positions"]) == {"tag", "phone"}
    # Where a tracker is, not what each scanner measured
    shown = {"key", "x", "y", "room", "present", "floor", "level"}
    assert set(msg["result"]["positions"]["tag"]) == shown

    await client.send_json_auto_id({"type": WS_SUBSCRIBE})
    msg = await client.receive_json()
    assert msg["success"]
    msg = await client.receive_json()
    assert msg["event"]["floorplan"] == card_plan
    assert "calibration" not in msg["event"]
    assert set(msg["event"]["positions"]["tag"]) == shown

    # A run going: positions without the run, and no event for its start
    clock(1000.0)
    await entry.runtime_data.coordinator.async_start_calibration("tag", 2.0, 2.0, 0.3)
    scanner_devices[TAG] = [scanner_device(scanners["living"], TAG, -60, 1001.0)]
    clock(1002.0)
    await entry.runtime_data.coordinator.async_refresh()
    msg = await client.receive_json()
    assert set(msg["event"]) == {"positions"}
    assert set(msg["event"]["positions"]["tag"]) == shown
    assert msg["event"]["positions"]["tag"]["x"] is not None
    await entry.runtime_data.coordinator.async_stop_calibration()

    await entry.runtime_data.store.async_save(make_plan(settings={"max_distance": 9}))
    msg = await client.receive_json()
    assert msg["event"] == {"floorplan": card_plan, "offline": ["living", "kitchen", "bedroom"]}


async def test_subscribe_follows_a_reload(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    scanner_devices: ScannerDevices,
    scanners: dict[str, FakeScanner],
    clock: Callable[[float], None],
) -> None:
    """After a reload the subscription gets a snapshot of the new entry and its positions."""
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": WS_SUBSCRIBE})
    msg = await client.receive_json()
    subscription = msg["id"]
    await client.receive_json()
    old_coordinator = entry.runtime_data.coordinator

    await client.send_json_auto_id(
        {"type": WS_SET_FLOORPLAN, "floorplan": make_plan(settings={"max_distance": 9}).as_dict()}
    )
    # The save reaches the old listener, the reload sends a new snapshot
    events = [await client.receive_json() for _ in range(3)]
    kinds = [set(e["event"]) for e in events if e["type"] == "event"]
    assert {"floorplan", "offline", "calibration"} in kinds
    assert {"floorplan", "positions", "offline", "calibration", "about"} in kinds
    await hass.async_block_till_done()
    assert entry.runtime_data.coordinator is not old_coordinator

    scanner_devices[TAG] = [
        scanner_device(scanners["living"], TAG, rssi_exact(1.0, -60, 0.8, 0.3), 1000.0)  # type: ignore[arg-type]
    ]
    clock(1001.0)
    await entry.runtime_data.coordinator.async_refresh()
    msg = await client.receive_json()
    assert msg["event"]["positions"]["tag"]["room"] == "Living room"

    await client.send_json_auto_id({"type": "unsubscribe_events", "subscription": subscription})
    msg = await client.receive_json()
    assert msg["success"]
    # Gone from the rebind list as well: a reload reaches nobody
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    await client.send_json_auto_id({"type": WS_GET_FLOORPLAN})
    msg = await client.receive_json()
    assert msg["success"]


async def test_calibration_saved_on_stop(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    clock: Callable[[float], None],
) -> None:
    """A stop saves the tracker's reference power and pairs from its runs; the scanners stay.

    The tag lies at 2 / 2 with a true reference power of -62 dBm and the
    kitchen plug hearing it 3 dB louder than the model says: the fit puts the
    mean over the scanners into the reference power and the rest into the pairs.
    """
    client = await hass_ws_client(hass)
    runtime = entry.runtime_data
    plan = runtime.store.plan
    clock(1000.0)
    await client.send_json_auto_id({"type": WS_CALIBRATION_START, "tracker": "tag", "x": 2, "y": 2})
    assert (await client.receive_json())["success"]
    extra = {"living": 0.0, "kitchen": 3.0, "bedroom": 0.0}
    for scanner in plan.scanners:
        distance = math.hypot(2 - scanner.x, 2 - scanner.y)
        rssi = rssi_exact(distance, -62 + extra[scanner.key], scanner.z, 0.3)
        for i in range(3):
            runtime.calibration.add_sample(scanner.key, 1001.0 + i, rssi)
    clock(1060.0)
    await client.send_json_auto_id({"type": WS_CALIBRATION_STOP})
    msg = await client.receive_json()
    assert msg["success"], msg
    fit = msg["result"]["fit"]
    assert fit["ref_power"] == {"old": -60.0, "new": -61.0}
    assert fit["pairs"] == {
        "living": {"old": 0.0, "new": -1.0},
        "kitchen": {"old": 0.0, "new": 2.0},
        "bedroom": {"old": 0.0, "new": -1.0},
    }
    assert fit["rms"]["new"] == pytest.approx(0.0, abs=0.01)
    assert fit["rms"]["old"] > 1
    assert (fit["runs"], fit["samples"]) == (1, 9)
    saved = runtime.store.plan
    tag = saved.tracker("tag")
    assert tag is not None and tag.ref_power == -61.0
    assert saved.pair_offset("kitchen", "tag") == 2.0
    assert [s.rssi_offset for s in saved.scanners] == [s.rssi_offset for s in plan.scanners]
    assert saved.settings == plan.settings
    run_id = msg["result"]["id"]

    # Again on request; an unknown tracker and one without runs fail
    await client.send_json_auto_id({"type": WS_CALIBRATION_FIT, "tracker": "tag"})
    msg = await client.receive_json()
    assert msg["success"]
    assert msg["result"]["ref_power"] == {"old": -61.0, "new": -61.0}
    await client.send_json_auto_id({"type": WS_CALIBRATION_FIT, "tracker": "nope"})
    assert (await client.receive_json())["error"]["code"] == "not_found"
    await client.send_json_auto_id({"type": WS_CALIBRATION_FIT, "tracker": "phone"})
    assert (await client.receive_json())["error"]["code"] == "calibration_failed"

    # The last run deleted: the values stay
    await client.send_json_auto_id({"type": WS_CALIBRATION_DELETE, "run_id": run_id})
    msg = await client.receive_json()
    assert msg["success"]
    assert msg["result"]["fit"] is None
    assert runtime.store.plan.pair_offset("kitchen", "tag") == 2.0


async def test_calibration_delete_refits(
    hass: HomeAssistant, entry: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    """Deleting one of two runs fits the tracker from the other one."""
    client = await hass_ws_client(hass)
    runtime = entry.runtime_data
    plan = runtime.store.plan
    good = synthetic_run(plan, "good", "tag", 2.0, 2.0, -62.0, {})
    bad = synthetic_run(plan, "bad", "tag", 2.0, 2.0, -80.0, {})
    runtime.calibration.runs.extend([good, bad])
    await client.send_json_auto_id({"type": WS_CALIBRATION_DELETE, "run_id": "bad"})
    msg = await client.receive_json()
    assert msg["success"]
    assert msg["result"]["fit"]["ref_power"]["new"] == -62.0
    tag = runtime.store.plan.tracker("tag")
    assert tag is not None and tag.ref_power == -62.0


async def test_calibration_delete_stale(
    hass: HomeAssistant, entry: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    """Runs from another scanner setup go and their trackers are fitted from the runs left.

    A run that does not tell its setup stays, and so does a going one; a
    tracker without a run left keeps its values.
    """
    client = await hass_ws_client(hass)
    runtime = entry.runtime_data
    plan = runtime.store.plan
    now = {"living": (1.0, 1.0, 0.8), "kitchen": (9.0, 1.0, 2.0), "bedroom": (1.0, 8.0, 0.5)}
    moved = now | {"kitchen": (7.0, 1.0, 2.0)}
    good = replace(synthetic_run(plan, "good", "tag", 2.0, 2.0, -62.0, {}), scanners=now)
    old = replace(synthetic_run(plan, "old", "tag", 2.0, 2.0, -80.0, {}), scanners=moved)
    unknown = synthetic_run(plan, "unknown", "phone", 3.0, 3.0, -60.0, {})
    lone = replace(synthetic_run(plan, "lone", "phone", 3.0, 3.0, -90.0, {}), scanners=moved)
    runtime.calibration.runs.extend([good, old, unknown, lone])
    going = await runtime.calibration.async_start("tag", 5.0, 5.0, 0.3, 1000.0, scanners=moved)

    await client.send_json_auto_id({"type": WS_CALIBRATION_DELETE_STALE})
    msg = await client.receive_json()
    assert msg["success"], msg
    assert msg["result"]["deleted"] == 2
    assert [r["id"] for r in msg["result"]["runs"]] == ["good", "unknown", going.id]
    assert msg["result"]["fits"]["tag"]["ref_power"]["new"] == -62.0
    assert msg["result"]["fits"]["phone"]["ref_power"]["new"] == -60.0
    tag = runtime.store.plan.tracker("tag")
    assert tag is not None and tag.ref_power == -62.0

    # Nothing outdated left: nothing to delete, nothing fitted
    await client.send_json_auto_id({"type": WS_CALIBRATION_DELETE_STALE})
    msg = await client.receive_json()
    assert msg["result"]["deleted"] == 0
    assert msg["result"]["fits"] == {}


async def test_calibration_delete_stale_keeps_values(
    hass: HomeAssistant, entry: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    """A tracker whose only run was outdated keeps its values."""
    client = await hass_ws_client(hass)
    runtime = entry.runtime_data
    plan = runtime.store.plan
    before = plan.tracker("tag")
    moved = {"living": (4.0, 1.0, 0.8), "kitchen": (9.0, 1.0, 2.0), "bedroom": (1.0, 8.0, 0.5)}
    runtime.calibration.runs.append(
        replace(synthetic_run(plan, "old", "tag", 2.0, 2.0, -80.0, {}), scanners=moved)
    )
    await client.send_json_auto_id({"type": WS_CALIBRATION_DELETE_STALE})
    msg = await client.receive_json()
    assert msg["result"]["deleted"] == 1
    assert msg["result"]["fits"] == {"tag": None}
    assert runtime.store.plan.tracker("tag") == before


async def test_rename_tracker(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    device_registry: dr.DeviceRegistry,
) -> None:
    """A new name keeps the key and the entity ids; the device follows without a reload."""
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {"type": WS_SET_SCANNER, "key": "living", "pair_offsets": {"tag": 1.5}}
    )
    assert (await client.receive_json())["success"]
    runtime = entry.runtime_data
    await client.send_json_auto_id({"type": WS_SET_TRACKER, "key": "tag", "name": "  Key ring "})
    msg = await client.receive_json()
    assert msg["success"], msg
    assert msg["result"]["key"] == "tag"
    assert msg["result"]["name"] == "Key ring"
    assert msg["result"]["height"] == 0.3
    assert msg["result"]["pair_offsets"] == {"living": 1.5}
    await hass.async_block_till_done()
    # No reload: the same coordinator, the same entity, its name from the device
    assert entry.runtime_data is runtime
    device = device_registry.async_get_device_by_identifier((DOMAIN, "tag"), entry.entry_id)
    assert device is not None and device.name == "Key ring"
    state = hass.states.get("sensor.tag_room")
    assert state is not None and state.attributes["friendly_name"] == "Key ring Room"
    assert hass.states.get("device_tracker.tag_presence") is not None
    # The other tracker keeps its device name
    other = device_registry.async_get_device_by_identifier((DOMAIN, "phone"), entry.entry_id)
    assert other is not None and other.name == "Phone"

    # A name the user gave the device stays on top
    device_registry.async_update_device(device.id, name_by_user="Mine")
    await client.send_json_auto_id({"type": WS_SET_TRACKER, "key": "tag", "name": "Keys"})
    assert (await client.receive_json())["success"]
    await hass.async_block_till_done()
    device = device_registry.async_get_device_by_identifier((DOMAIN, "tag"), entry.entry_id)
    assert device is not None and (device.name, device.name_by_user) == ("Keys", "Mine")
    state = hass.states.get("sensor.tag_room")
    assert state is not None and state.attributes["friendly_name"] == "Mine Room"

    # Empty, blank or overlong names are refused and nothing changes
    for name in ("", "   ", "x" * 81):
        await client.send_json_auto_id({"type": WS_SET_TRACKER, "key": "tag", "name": name})
        msg = await client.receive_json()
        assert msg["error"]["code"] == "invalid_format", name
    tag = entry.runtime_data.store.plan.tracker("tag")
    assert tag is not None and tag.name == "Keys"
    await client.send_json_auto_id({"type": WS_SET_TRACKER, "key": "tag", "name": "x" * 80})
    assert (await client.receive_json())["success"]


async def test_rename_scanner(
    hass: HomeAssistant, entry: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    """A new name keeps the key, the place and the pairs of a scanner."""
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {"type": WS_SET_SCANNER, "key": "living", "pair_offsets": {"tag": 1.5}}
    )
    assert (await client.receive_json())["success"]
    await client.send_json_auto_id({"type": WS_SET_SCANNER, "key": "living", "name": " Sofa plug "})
    msg = await client.receive_json()
    assert msg["success"], msg
    assert msg["result"] == {
        "key": "living",
        "name": "Sofa plug",
        "source": SCANNER_LIVING,
        "x": 1.0,
        "y": 1.0,
        "z": 0.8,
        "rssi_offset": 0.0,
        "pair_offsets": {"tag": 1.5},
    }
    living = entry.runtime_data.store.plan.scanner("living")
    assert living is not None and living.name == "Sofa plug"
    for name in ("", " ", "x" * 81):
        await client.send_json_auto_id({"type": WS_SET_SCANNER, "key": "living", "name": name})
        msg = await client.receive_json()
        assert msg["error"]["code"] == "invalid_format", name


async def test_calibration_keeps_the_scanners_and_clears(
    hass: HomeAssistant, entry: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    """A run started on the page keeps where the scanners stood; clear deletes every run, a going one too."""
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": WS_CALIBRATION_START, "tracker": "tag", "x": 1, "y": 1})
    msg = await client.receive_json()
    assert msg["result"]["scanners"] == {
        "living": [1.0, 1.0, 0.8],
        "kitchen": [9.0, 1.0, 2.0],
        "bedroom": [1.0, 8.0, 0.5],
    }
    stored = entry.runtime_data.calibration.runs[0]
    assert stored.scanners is not None and stored.scanners["kitchen"] == (9.0, 1.0, 2.0)

    await client.send_json_auto_id({"type": WS_CALIBRATION_CLEAR})
    msg = await client.receive_json()
    assert msg["result"] == {"active": None, "runs": [], "guide": ANY}
    assert entry.runtime_data.calibration.active is None
    assert entry.runtime_data.calibration.runs == []
