"""WebSocket commands: the card reads the plan and the positions, admins change the plan."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import timedelta
from typing import TYPE_CHECKING, Any

import probatio

from homeassistant.components.websocket_api import (
    ActiveConnection,
    async_register_command,
    async_response,
    event_message,
    require_admin,
    websocket_command,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util.hass_dict import HassKey

from .accuracy import accuracy, propose
from .catalog import (
    LayoutProblem,
    add_scanner,
    add_tracker,
    candidates,
    layout_yaml,
    offline_scanners,
    remove_scanner,
    remove_tracker,
    scanner_names,
    with_areas,
    with_layout,
    with_layout_data,
)
from .const import (
    DOMAIN,
    SCANNER_CHECK_SECONDS,
    WS_ADD_SCANNER,
    WS_ADD_TRACKER,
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
    WS_CANDIDATES,
    WS_COVERAGE_MEASURED,
    WS_COVERAGE_MODEL,
    WS_COVERAGE_RESET,
    WS_GET_FLOORPLAN,
    WS_GET_LAYOUT,
    WS_HISTORY,
    WS_IGNORE,
    WS_REMOVE_SCANNER,
    WS_REMOVE_TRACKER,
    WS_SCANNER_QUALITY,
    WS_SCANNER_SYSTEM,
    WS_SET_FLOORPLAN,
    WS_SET_LAYOUT,
    WS_SET_SCANNER,
    WS_SET_SETTINGS,
    WS_SET_TRACKER,
    WS_SUBSCRIBE,
)
from .coverage import model, parse_probes
from .history import to_wire
from .model import (
    NAME,
    NUMBER,
    Floorplan,
    replace_scanner,
    with_calibration,
    with_pair_offsets,
    with_scanner_position,
    with_settings,
)
from .quality import contribution
from .solver import CalibrationError
from .system import async_scanner_system, scanner_domain

if TYPE_CHECKING:
    from . import RuntimeData

DATA_WEBSOCKET: HassKey[bool] = HassKey(f"{DOMAIN}_websocket")
# The subscriptions' rebind callbacks: a reload of the entry replaces the
# coordinator and the stores, and every subscription follows to the new ones
DATA_SUBSCRIPTIONS: HassKey[set[Callable[[RuntimeData], None]]] = HassKey(f"{DOMAIN}_subscriptions")

ERR_NOT_LOADED = "not_loaded"
ERR_NOT_FOUND = "not_found"
ERR_INVALID = "invalid_format"
ERR_RUNNING = "calibration_running"
ERR_NOT_RUNNING = "no_calibration"
ERR_CALIBRATION = "calibration_failed"


@callback
def async_rebind_subscriptions(hass: HomeAssistant, runtime: RuntimeData) -> None:
    """Point every subscription at the entry just set up, with a fresh snapshot."""
    for rebind in list(hass.data.get(DATA_SUBSCRIPTIONS, ())):
        rebind(runtime)


@callback
def async_register_websocket(hass: HomeAssistant) -> None:
    """Register the commands once."""
    if DATA_WEBSOCKET in hass.data:
        return
    hass.data[DATA_WEBSOCKET] = True
    hass.data[DATA_SUBSCRIPTIONS] = set()
    async_register_command(hass, ws_get_floorplan)
    async_register_command(hass, ws_subscribe)
    async_register_command(hass, ws_set_scanner)
    async_register_command(hass, ws_set_tracker)
    async_register_command(hass, ws_set_settings)
    async_register_command(hass, ws_set_floorplan)
    async_register_command(hass, ws_candidates)
    async_register_command(hass, ws_ignore)
    async_register_command(hass, ws_scanner_system)
    async_register_command(hass, ws_scanner_quality)
    async_register_command(hass, ws_add_scanner)
    async_register_command(hass, ws_add_tracker)
    async_register_command(hass, ws_remove_scanner)
    async_register_command(hass, ws_remove_tracker)
    async_register_command(hass, ws_get_layout)
    async_register_command(hass, ws_set_layout)
    async_register_command(hass, ws_calibration_start)
    async_register_command(hass, ws_calibration_stop)
    async_register_command(hass, ws_calibration_list)
    async_register_command(hass, ws_calibration_delete)
    async_register_command(hass, ws_calibration_delete_stale)
    async_register_command(hass, ws_calibration_clear)
    async_register_command(hass, ws_calibration_solve)
    async_register_command(hass, ws_calibration_apply)
    async_register_command(hass, ws_calibration_fit)
    async_register_command(hass, ws_history)
    async_register_command(hass, ws_coverage_model)
    async_register_command(hass, ws_coverage_measured)
    async_register_command(hass, ws_coverage_reset)
    async_register_command(hass, ws_calibration_accuracy)


def _runtime(hass: HomeAssistant) -> RuntimeData | None:
    """Return the runtime data of the loaded entry."""
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.state is ConfigEntryState.LOADED:
            data: RuntimeData = entry.runtime_data
            return data
    return None


def _positions(runtime: RuntimeData, admin: bool) -> dict[str, Any]:
    """Return the positions; the readings of the scanners stay with the administrators."""
    return {
        key: p.as_dict() if admin else p.as_shown() for key, p in runtime.coordinator.data.items()
    }


def _plan(plan: Floorplan, admin: bool) -> dict[str, Any]:
    """Return the plan for a connection; other users get what the card draws.

    Bluetooth addresses, device ids, scanner sources and the calibration stay
    with the administrators, as do the readings of the scanners in the positions.
    """
    if admin:
        return plan.as_dict()
    whole = plan.as_dict()
    return {
        **{key: whole[key] for key in ("floors", "rooms", "openings", "stairs") if key in whole},
        "scanners": [
            {"key": s.key, "name": s.name, "x": s.x, "y": s.y, "z": s.z}
            | ({"paused": True} if s.paused else {})
            | ({"floor": s.floor} if s.floor else {})
            for s in plan.scanners
        ],
        "trackers": [
            {"key": t.key, "name": t.name} | ({"paused": True} if t.paused else {})
            for t in plan.trackers
        ],
    }


def _offline(runtime: RuntimeData) -> list[str]:
    """Return the keys of the scanners that received nothing within the last minute."""
    return offline_scanners(runtime.coordinator.hass, runtime.store.plan)


def _snapshot(runtime: RuntimeData, admin: bool) -> dict[str, Any]:
    snapshot: dict[str, Any] = {
        "floorplan": _plan(runtime.store.plan, admin),
        "positions": _positions(runtime, admin),
        "offline": _offline(runtime),
    }
    if admin:
        snapshot["calibration"] = runtime.calibration.as_event(runtime.store.plan)
        snapshot["about"] = runtime.about
    return snapshot


@websocket_command({probatio.Required("type"): WS_GET_FLOORPLAN})
@callback
def ws_get_floorplan(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Return the floor plan and the current positions."""
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    connection.send_result(msg["id"], _snapshot(runtime, connection.user.is_admin))


@websocket_command({probatio.Required("type"): WS_SUBSCRIBE})
@callback
def ws_subscribe(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Send the plan, the positions and the runs now, then every change of any of them.

    The scanners that went silent are looked at every few seconds, because a
    silent scanner need not change any position. A reload of the entry sends a fresh snapshot of the new one. Users who are
    no administrators get the plan and the positions as the card draws them, without the scanners' readings, and no runs.
    """
    admin = connection.user.is_admin
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    removers: list[CALLBACK_TYPE] = []

    @callback
    def _send(event: dict[str, Any]) -> None:
        connection.send_message(event_message(msg["id"], event))

    @callback
    def _unbind() -> None:
        for remove in removers:
            remove()
        removers.clear()

    @callback
    def _bind(runtime: RuntimeData) -> None:
        _unbind()

        @callback
        def _send_positions() -> None:
            # A going run sends its progress itself, every refresh
            _send({"positions": _positions(runtime, admin)})

        offline = _offline(runtime)

        @callback
        def _send_plan() -> None:
            nonlocal offline
            offline = _offline(runtime)
            event: dict[str, Any] = {
                "floorplan": _plan(runtime.store.plan, admin),
                "offline": offline,
            }
            # The guide follows the scanners and rooms of the plan
            if admin:
                event["calibration"] = runtime.calibration.as_event(runtime.store.plan)
            _send(event)

        @callback
        def _check_offline(_now: Any) -> None:
            nonlocal offline
            if (now := _offline(runtime)) != offline:
                offline = now
                _send({"offline": offline})

        removers.append(runtime.coordinator.async_add_listener(_send_positions))
        removers.append(runtime.store.async_add_listener(_send_plan))
        removers.append(
            async_track_time_interval(
                hass, _check_offline, timedelta(seconds=SCANNER_CHECK_SECONDS)
            )
        )
        if admin:
            removers.append(
                runtime.calibration.async_add_listener(
                    lambda: _send({"calibration": runtime.calibration.as_event(runtime.store.plan)})
                )
            )
        _send(_snapshot(runtime, admin))

    @callback
    def _unsubscribe() -> None:
        hass.data[DATA_SUBSCRIPTIONS].discard(_bind)
        _unbind()

    hass.data[DATA_SUBSCRIPTIONS].add(_bind)
    connection.subscriptions[msg["id"]] = _unsubscribe
    connection.send_result(msg["id"])
    _bind(runtime)


PAIRS = {cv.string: probatio.Any(None, NUMBER)}


def _check_pairs(keys: Any, lookup: Any, what: str) -> str | None:
    """Return the first unknown key of a pair table, or None."""
    return next((f"no {what} {key}" for key in keys if lookup(key) is None), None)


@require_admin
@websocket_command(
    {
        probatio.Required("type"): WS_SET_SCANNER,
        probatio.Required("key"): cv.string,
        probatio.Optional("name"): NAME,
        probatio.Optional("x"): NUMBER,
        probatio.Optional("y"): NUMBER,
        probatio.Optional("z"): NUMBER,
        probatio.Optional("rssi_offset"): NUMBER,
        probatio.Optional("paused"): cv.boolean,
        probatio.Optional("floor"): cv.slug,
        probatio.Optional("pair_offsets"): PAIRS,
    }
)
@async_response
async def ws_set_scanner(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Change a scanner: name, position, height, floor, offset, paused, its pairs; what is not given stays.

    The key stays with a new name, and with it the pairs and the calibration runs.
    """
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    plan = runtime.store.plan
    if (scanner := plan.scanner(msg["key"])) is None:
        connection.send_error(msg["id"], ERR_NOT_FOUND, f"no scanner {msg['key']}")
        return
    pairs = msg.get("pair_offsets", {})
    if (problem := _check_pairs(pairs, plan.tracker, "tracker")) is not None:
        connection.send_error(msg["id"], ERR_NOT_FOUND, problem)
        return
    changed = with_scanner_position(
        scanner, msg.get("x", scanner.x), msg.get("y", scanner.y), msg.get("z")
    )
    if "name" in msg:
        changed = replace(changed, name=msg["name"])
    if "rssi_offset" in msg:
        changed = replace(changed, rssi_offset=msg["rssi_offset"])
    if "paused" in msg:
        changed = replace(changed, paused=msg["paused"])
    if "floor" in msg:
        if msg["floor"] not in {f.key for f in plan.floors}:
            connection.send_error(msg["id"], ERR_NOT_FOUND, f"no floor {msg['floor']}")
            return
        changed = replace(changed, floor=msg["floor"])
    plan = replace_scanner(plan, changed)
    if pairs:
        plan = with_pair_offsets(plan, scanner.key, pairs)
    await runtime.store.async_save(plan)
    connection.send_result(
        msg["id"],
        {**changed.as_dict(), "pair_offsets": dict(plan.pair_offsets.get(scanner.key, {}))},
    )


@require_admin
@websocket_command(
    {
        probatio.Required("type"): WS_SET_TRACKER,
        probatio.Required("key"): cv.string,
        probatio.Optional("name"): NAME,
        probatio.Optional("height"): NUMBER,
        probatio.Optional("ref_power"): probatio.Any(None, NUMBER),
        # null takes height ∓ height_spread again
        probatio.Optional("height_min"): probatio.Any(None, NUMBER),
        probatio.Optional("height_max"): probatio.Any(None, NUMBER),
        probatio.Optional("paused"): cv.boolean,
        probatio.Optional("pair_offsets"): PAIRS,
    }
)
@async_response
async def ws_set_tracker(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Change a tracker: name, height, its range of heights, reference power (null for the default), paused, its pairs per scanner.

    The key stays with a new name, and with it the entity ids, the pairs and the
    calibration runs; the tracker's device takes the name without a reload.
    """
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    plan = runtime.store.plan
    if (tracker := plan.tracker(msg["key"])) is None:
        connection.send_error(msg["id"], ERR_NOT_FOUND, f"no tracker {msg['key']}")
        return
    pairs = msg.get("pair_offsets", {})
    if (problem := _check_pairs(pairs, plan.scanner, "scanner")) is not None:
        connection.send_error(msg["id"], ERR_NOT_FOUND, problem)
        return
    changed = tracker
    if "name" in msg:
        changed = replace(changed, name=msg["name"])
    if "height" in msg:
        changed = replace(changed, height=msg["height"])
    if "ref_power" in msg:
        changed = replace(changed, ref_power=msg["ref_power"])
    for bound in ("height_min", "height_max"):
        if bound in msg:
            changed = replace(changed, **{bound: msg[bound]})
    if (
        changed.height_min is not None
        and changed.height_max is not None
        and changed.height_min > changed.height_max
    ):
        connection.send_error(msg["id"], ERR_INVALID, "height_min must not be above height_max")
        return
    if "paused" in msg:
        changed = replace(changed, paused=msg["paused"])
    plan = replace(
        plan, trackers=tuple(changed if t.key == tracker.key else t for t in plan.trackers)
    )
    for scanner_key, value in pairs.items():
        plan = with_pair_offsets(plan, scanner_key, {tracker.key: value})
    await runtime.store.async_save(plan)
    connection.send_result(
        msg["id"],
        {
            **changed.as_dict(),
            "pair_offsets": {
                scanner_key: ts[tracker.key]
                for scanner_key, ts in plan.pair_offsets.items()
                if tracker.key in ts
            },
        },
    )


@require_admin
@websocket_command(
    {probatio.Required("type"): WS_SET_SETTINGS, probatio.Required("settings"): dict}
)
@async_response
async def ws_set_settings(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Change some of the settings; the others stay. No reload."""
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    try:
        plan = with_settings(runtime.store.plan, msg["settings"])
    except probatio.Invalid as err:
        connection.send_error(msg["id"], ERR_INVALID, str(err))
        return
    await runtime.store.async_save(plan)
    connection.send_result(msg["id"], plan.settings.as_dict())


async def _async_replace(hass: HomeAssistant, runtime: RuntimeData, plan: Floorplan) -> None:
    """Save a new plan and reload the entry, so the entities follow the trackers."""
    await runtime.store.async_save(plan)
    assert runtime.coordinator.config_entry is not None
    hass.config_entries.async_schedule_reload(runtime.coordinator.config_entry.entry_id)


@require_admin
@websocket_command(
    {probatio.Required("type"): WS_SET_FLOORPLAN, probatio.Required("floorplan"): dict}
)
@async_response
async def ws_set_floorplan(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Replace the whole floor plan."""
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    try:
        plan = with_areas(hass, Floorplan.from_dict(msg["floorplan"]))
    except (probatio.Invalid, LayoutProblem) as err:
        connection.send_error(msg["id"], ERR_INVALID, str(err))
        return
    await _async_replace(hass, runtime, plan)
    connection.send_result(msg["id"], plan.as_dict())


@require_admin
@websocket_command(
    {
        probatio.Required("type"): WS_CALIBRATION_START,
        probatio.Required("tracker"): cv.string,
        probatio.Required("x"): NUMBER,
        probatio.Required("y"): NUMBER,
        probatio.Optional("height"): NUMBER,
        probatio.Optional("auto_stop", default=False): cv.boolean,
        probatio.Optional("floor"): cv.slug,
    }
)
@async_response
async def ws_calibration_start(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Start a calibration run: the tracker sits at x, y, at the height given or its own.

    With auto_stop, the run ends by itself once the scanners have enough.
    """
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    if (tracker := runtime.store.plan.tracker(msg["tracker"])) is None:
        connection.send_error(msg["id"], ERR_NOT_FOUND, f"no tracker {msg['tracker']}")
        return
    if runtime.calibration.active is not None:
        connection.send_error(msg["id"], ERR_RUNNING, "a calibration run is going")
        return
    height = msg.get("height", tracker.height)
    plan = runtime.store.plan
    floor = msg.get("floor", "")
    if floor and floor not in {f.key for f in plan.floors}:
        connection.send_error(msg["id"], ERR_NOT_FOUND, f"no floor {floor}")
        return
    run = await runtime.coordinator.async_start_calibration(
        tracker.key, msg["x"], msg["y"], height, msg["auto_stop"], floor
    )
    connection.send_result(msg["id"], run.summary())


@require_admin
@websocket_command({probatio.Required("type"): WS_CALIBRATION_STOP})
@async_response
async def ws_calibration_stop(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Stop the calibration run that is going and save the tracker's values from its runs."""
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    if runtime.calibration.active is None:
        connection.send_error(msg["id"], ERR_NOT_RUNNING, "no calibration run is going")
        return
    run, fit = await runtime.coordinator.async_stop_calibration()
    connection.send_result(msg["id"], {**run.summary(), "fit": fit})


@require_admin
@websocket_command(
    {
        probatio.Required("type"): WS_CALIBRATION_LIST,
        probatio.Optional("samples", default=False): cv.boolean,
    }
)
@callback
def ws_calibration_list(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Return the runs: their summaries, or with every sample when asked."""
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    result = runtime.calibration.as_event(runtime.store.plan)
    if msg["samples"]:
        result["runs"] = [run.as_dict() for run in runtime.calibration.runs]
    connection.send_result(msg["id"], result)


@require_admin
@websocket_command(
    {probatio.Required("type"): WS_CALIBRATION_DELETE, probatio.Required("run_id"): cv.string}
)
@async_response
async def ws_calibration_delete(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Delete a run; the tracker's values follow from the runs that are left.

    Without a run left the tracker keeps its values.
    """
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    if (run := runtime.calibration.get(msg["run_id"])) is None:
        connection.send_error(msg["id"], ERR_NOT_FOUND, f"no run {msg['run_id']}")
        return
    await runtime.calibration.async_delete(run.id)
    fit = None if run.running else await runtime.coordinator.async_fit_tracker(run.tracker)
    connection.send_result(
        msg["id"], {**runtime.calibration.as_event(runtime.store.plan), "fit": fit}
    )


@require_admin
@websocket_command({probatio.Required("type"): WS_CALIBRATION_DELETE_STALE})
@async_response
async def ws_calibration_delete_stale(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Delete every run from another scanner setup; each tracker's values follow from its runs left.

    A tracker without a run left keeps its values; its fit is None.
    """
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    stale = await runtime.calibration.async_delete_stale(runtime.store.plan)
    fits = {
        tracker: await runtime.coordinator.async_fit_tracker(tracker)
        for tracker in sorted({run.tracker for run in stale})
    }
    connection.send_result(
        msg["id"],
        {
            **runtime.calibration.as_event(runtime.store.plan),
            "deleted": len(stale),
            "fits": fits,
        },
    )


@require_admin
@websocket_command({probatio.Required("type"): WS_CALIBRATION_CLEAR})
@async_response
async def ws_calibration_clear(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Delete every run, a going one included; the trackers and scanners keep their values."""
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    await runtime.calibration.async_clear()
    connection.send_result(msg["id"], runtime.calibration.as_event(runtime.store.plan))


@require_admin
@websocket_command(
    {
        probatio.Required("type"): WS_CALIBRATION_SOLVE,
        probatio.Optional("attenuation", default=False): cv.boolean,
        probatio.Optional("walls", default=False): cv.boolean,
    }
)
@async_response
async def ws_calibration_solve(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Return the proposal from all finished runs; nothing is written."""
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    try:
        # Places every run again for each pair of values: off the event loop
        proposal = await hass.async_add_executor_job(
            propose,
            runtime.store.plan,
            list(runtime.calibration.runs),
            msg["attenuation"],
            msg["walls"],
        )
    except CalibrationError as err:
        connection.send_error(msg["id"], ERR_CALIBRATION, str(err))
        return
    connection.send_result(msg["id"], proposal)


@require_admin
@websocket_command({probatio.Required("type"): WS_CALIBRATION_ACCURACY})
@async_response
async def ws_calibration_accuracy(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Return how far off, in metres, every run is placed with the values as they are."""
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    result = await hass.async_add_executor_job(
        accuracy, runtime.store.plan, list(runtime.calibration.runs)
    )
    connection.send_result(msg["id"], result)


@require_admin
@websocket_command(
    {
        probatio.Required("type"): WS_CALIBRATION_APPLY,
        probatio.Optional("attenuation"): NUMBER,
        probatio.Optional("wall_loss"): probatio.All(NUMBER, probatio.Range(min=0.0, max=30.0)),
        probatio.Optional("trackers", default=dict): {cv.string: NUMBER},
        probatio.Optional("scanners", default=dict): {cv.string: NUMBER},
        probatio.Optional("pairs", default=dict): {cv.string: {cv.string: NUMBER}},
    }
)
@async_response
async def ws_calibration_apply(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Write the values given into the plan and reload the entry."""
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    if runtime.calibration.active is not None:
        connection.send_error(msg["id"], ERR_RUNNING, "stop the calibration run first")
        return
    try:
        plan = with_calibration(
            runtime.store.plan,
            msg.get("attenuation"),
            msg["trackers"],
            msg["scanners"],
            msg["pairs"],
        )
    except LookupError as err:
        connection.send_error(msg["id"], ERR_NOT_FOUND, str(err))
        return
    if "wall_loss" in msg:
        plan = with_settings(plan, {"wall_loss": msg["wall_loss"]})
    await _async_replace(hass, runtime, plan)
    connection.send_result(msg["id"], plan.as_dict())


@require_admin
@websocket_command(
    {probatio.Required("type"): WS_CALIBRATION_FIT, probatio.Required("tracker"): cv.string}
)
@async_response
async def ws_calibration_fit(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Save the tracker's values from its runs again, as a stop does."""
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    if runtime.store.plan.tracker(msg["tracker"]) is None:
        connection.send_error(msg["id"], ERR_NOT_FOUND, f"no tracker {msg['tracker']}")
        return
    if (fit := await runtime.coordinator.async_fit_tracker(msg["tracker"])) is None:
        connection.send_error(msg["id"], ERR_CALIBRATION, f"no usable run of {msg['tracker']}")
        return
    connection.send_result(msg["id"], fit)


@require_admin
@websocket_command({probatio.Required("type"): WS_CANDIDATES})
@callback
def ws_candidates(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Return the scanners and the trackable devices that are not on the plan yet."""
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    connection.send_result(msg["id"], candidates(hass, runtime.store.plan))


@require_admin
@websocket_command(
    {probatio.Required("type"): WS_SCANNER_SYSTEM, probatio.Required("key"): cv.string}
)
@async_response
async def ws_scanner_system(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Return the system details of a scanner on the plan: its device and how it is doing."""
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    if (scanner := runtime.store.plan.scanner(msg["key"])) is None:
        connection.send_error(msg["id"], ERR_NOT_FOUND, f"no scanner {msg['key']}")
        return
    connection.send_result(msg["id"], await async_scanner_system(hass, scanner.source))


@require_admin
@websocket_command(
    {
        probatio.Required("type"): WS_IGNORE,
        # scanner:<source>, device:<device id> or address:<address>, as candidates names it
        probatio.Required("item"): probatio.All(
            cv.string, probatio.Match(r"^(scanner|device|address):.+$")
        ),
        probatio.Optional("ignored", default=True): cv.boolean,
    }
)
@async_response
async def ws_ignore(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Stop or start suggesting a scanner or a device; returns the suggestions as candidates does."""
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    plan = runtime.store.plan
    ignored = [i for i in plan.ignored if i != msg["item"]]
    if msg["ignored"]:
        ignored.append(msg["item"])
    plan = replace(plan, ignored=tuple(ignored))
    await runtime.store.async_save(plan)
    connection.send_result(msg["id"], candidates(hass, plan))


@require_admin
@websocket_command(
    {probatio.Required("type"): WS_SCANNER_QUALITY, probatio.Optional("key"): cv.string}
)
@async_response
async def ws_scanner_quality(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Return how good a scanner is, with the findings; without a key, reception and fidelity of each."""
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    plan = runtime.store.plan
    quality = runtime.coordinator.quality
    if "key" not in msg:
        connection.send_result(
            msg["id"], {s.key: quality.summary(s.key) for s in plan.scanners if not s.paused}
        )
        return
    if (scanner := plan.scanner(msg["key"])) is None:
        connection.send_error(msg["id"], ERR_NOT_FOUND, f"no scanner {msg['key']}")
        return
    # The contribution walks the coverage model twice: off the event loop
    part = await hass.async_add_executor_job(contribution, plan, scanner.key)
    shelly = scanner_domain(hass, scanner.source) == "shelly"
    connection.send_result(msg["id"], quality.report(scanner.key, part, shelly))


@require_admin
@websocket_command(
    {
        probatio.Required("type"): WS_ADD_SCANNER,
        probatio.Required("source"): cv.string,
        probatio.Optional("name"): NAME,
        probatio.Optional("z", default=1.0): NUMBER,
        probatio.Optional("floor"): cv.slug,
    }
)
@async_response
async def ws_add_scanner(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Put a scanner of Home Assistant on the plan, in the middle; it is moved from there."""
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    source = msg["source"].upper()
    plan = runtime.store.plan
    if any(s.source == source for s in plan.scanners):
        connection.send_error(msg["id"], ERR_INVALID, f"scanner {source} is on the plan")
        return
    name = msg.get("name") or scanner_names(hass).get(source)
    if name is None:
        connection.send_error(msg["id"], ERR_NOT_FOUND, f"no scanner {source}")
        return
    floor = msg.get("floor", plan.floor_list[0].key)
    if floor not in {f.key for f in plan.floor_list}:
        connection.send_error(msg["id"], ERR_NOT_FOUND, f"no floor {floor}")
        return
    plan, scanner = add_scanner(plan, source, name, msg["z"], floor)
    await runtime.store.async_save(plan)
    connection.send_result(msg["id"], scanner.as_dict())


@require_admin
@websocket_command(
    {
        probatio.Required("type"): WS_ADD_TRACKER,
        probatio.Exclusive("address", "tracker"): cv.string,
        probatio.Exclusive("device_id", "tracker"): cv.string,
        probatio.Required("name"): NAME,
        probatio.Optional("height", default=1.0): NUMBER,
    }
)
@async_response
async def ws_add_tracker(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Put a device on the plan as a tracker; its device and entities follow without a reload."""
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    address = msg.get("address")
    device_id = msg.get("device_id")
    plan = runtime.store.plan
    if (address is None) == (device_id is None):
        connection.send_error(msg["id"], ERR_INVALID, "give address or device_id")
        return
    if any(
        (address and t.address == address.upper()) or (device_id and t.device_id == device_id)
        for t in plan.trackers
    ):
        connection.send_error(msg["id"], ERR_INVALID, "the device is on the plan")
        return
    try:
        plan, tracker = add_tracker(plan, msg["name"], address, device_id, msg["height"])
        plan = Floorplan.from_dict(plan.as_dict())
    except probatio.Invalid as err:
        connection.send_error(msg["id"], ERR_INVALID, str(err))
        return
    await runtime.store.async_save(plan)
    connection.send_result(msg["id"], tracker.as_dict())


@require_admin
@websocket_command(
    {probatio.Required("type"): WS_REMOVE_SCANNER, probatio.Required("key"): cv.string}
)
@async_response
async def ws_remove_scanner(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Take a scanner off the plan, with its pair corrections."""
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    if runtime.store.plan.scanner(msg["key"]) is None:
        connection.send_error(msg["id"], ERR_NOT_FOUND, f"no scanner {msg['key']}")
        return
    await runtime.store.async_save(remove_scanner(runtime.store.plan, msg["key"]))
    connection.send_result(msg["id"])


@require_admin
@websocket_command(
    {probatio.Required("type"): WS_REMOVE_TRACKER, probatio.Required("key"): cv.string}
)
@async_response
async def ws_remove_tracker(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Take a tracker off the plan; its device and entities go without a reload."""
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    if runtime.store.plan.tracker(msg["key"]) is None:
        connection.send_error(msg["id"], ERR_NOT_FOUND, f"no tracker {msg['key']}")
        return
    await runtime.store.async_save(remove_tracker(runtime.store.plan, msg["key"]))
    connection.send_result(msg["id"])


@require_admin
@websocket_command({probatio.Required("type"): WS_GET_LAYOUT})
@callback
def ws_get_layout(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Return the rooms and openings as YAML."""
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    connection.send_result(msg["id"], {"yaml": layout_yaml(runtime.store.plan)})


@require_admin
@websocket_command(
    {
        probatio.Required("type"): WS_SET_LAYOUT,
        # A layout is a few kilobytes; the limit keeps alias bombs out of the parser
        probatio.Exclusive("yaml", "layout"): probatio.All(str, probatio.Length(max=200_000)),
        # The same as data, from the drawing on the page
        probatio.Exclusive("layout", "layout"): dict,
    }
)
@async_response
async def ws_set_layout(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Replace the floors, rooms, openings and stairs, from YAML or as data; scanners, trackers and settings stay."""
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    if "yaml" not in msg and "layout" not in msg:
        connection.send_error(msg["id"], ERR_INVALID, "yaml or layout is required")
        return
    try:
        plan = with_areas(
            hass,
            with_layout(runtime.store.plan, msg["yaml"])
            if "yaml" in msg
            else with_layout_data(runtime.store.plan, msg["layout"]),
        )
    except LayoutProblem as err:
        connection.send_error(msg["id"], ERR_INVALID, str(err))
        return
    await runtime.store.async_save(plan)
    connection.send_result(msg["id"], {"yaml": layout_yaml(plan), "floorplan": plan.as_dict()})


@require_admin
@websocket_command({probatio.Required("type"): WS_HISTORY, probatio.Required("day"): cv.date})
@async_response
async def ws_history(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Return the tracks of one day (UTC) and the days there are.

    A point is [unix time, x, y, room]; x and y are null while the tracker is
    not seen. Between two points the tracker stayed where the first one says.
    """
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    day = msg["day"].isoformat()
    tracks = await runtime.history.async_day(day)
    connection.send_result(
        msg["id"], {"day": day, "days": runtime.history.days, "tracks": to_wire(tracks)}
    )


# Probe scanners a page may place at once
MAX_PROBES = 5
PROBE = probatio.Schema(
    {
        probatio.Required("x"): NUMBER,
        probatio.Required("y"): NUMBER,
        probatio.Optional("z"): NUMBER,
    }
)


@require_admin
@websocket_command(
    {
        probatio.Required("type"): WS_COVERAGE_MODEL,
        probatio.Optional("tracker"): cv.slug,
        probatio.Optional("level"): NUMBER,
        probatio.Optional("probes", default=list): probatio.All(
            [PROBE], probatio.Length(max=MAX_PROBES)
        ),
    }
)
@callback
def ws_coverage_model(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Return the predicted coverage for a tracker or the default values, with probe scanners."""
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    plan = runtime.store.plan
    tracker = None
    if "tracker" in msg and (tracker := plan.tracker(msg["tracker"])) is None:
        connection.send_error(msg["id"], ERR_NOT_FOUND, f"No tracker {msg['tracker']}")
        return
    connection.send_result(
        msg["id"], model(plan, tracker, parse_probes(msg["probes"]), msg.get("level"))
    )


@require_admin
@websocket_command(
    {
        probatio.Required("type"): WS_COVERAGE_MEASURED,
        probatio.Optional("tracker"): cv.slug,
        probatio.Optional("level"): NUMBER,
    }
)
@callback
def ws_coverage_measured(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Return the measured coverage of one tracker or all, over the days kept."""
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    plan = runtime.store.plan
    if "tracker" in msg and plan.tracker(msg["tracker"]) is None:
        connection.send_error(msg["id"], ERR_NOT_FOUND, f"No tracker {msg['tracker']}")
        return
    connection.send_result(
        msg["id"],
        {
            **runtime.coverage.measured(plan, msg.get("tracker"), msg.get("level")),
            "recording": plan.settings.history_days > 0,
        },
    )


@require_admin
@websocket_command({probatio.Required("type"): WS_COVERAGE_RESET})
@async_response
async def ws_coverage_reset(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Forget the measured coverage, after a scanner moved or came in."""
    if (runtime := _runtime(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BLE Floorplan is not set up")
        return
    await runtime.coverage.async_reset()
    connection.send_result(msg["id"], {})
