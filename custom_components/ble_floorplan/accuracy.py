"""How far off the positions are, in metres: the calibration runs placed again.

A run knows where the tracker really was. Its samples are placed as the live
positions are, before any smoothing, and compared with that place. The values
a run gave are left out for its own check: the tracker's reference power and
corrections come from its other runs. Otherwise a run would confirm itself. A
tracker with a single run has no other to take them from, so that run is placed
with the saved values and marked.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import replace
import math
import statistics
from typing import Any

from .calibration import CalibrationRun, setup_matches
from .const import (
    ACCURACY_SAME_PLACE,
    ACCURACY_STEP_SECONDS,
    RSSI_WINDOW_SECONDS,
    TUNE_ATTENUATIONS,
    TUNE_MAX_PARTS,
    TUNE_MIN_GAIN,
    TUNE_MIN_RUNS,
    TUNE_WALL_LOSSES,
)
from .engine import trilaterate
from .geometry import Point
from .locate import measurements_of
from .model import Floorplan, with_calibration
from .solver import CalibrationError, fit_tracker, solve


def _windows(run: CalibrationRun, active: set[str]) -> Iterator[dict[str, float]]:
    """Yield the median signal per scanner of one window after the other, as the coordinator takes them."""
    end = max((s[0] for samples in run.samples.values() for s in samples), default=0.0)
    at = min(RSSI_WINDOW_SECONDS, end)
    while at <= end:
        heard = {
            key: float(statistics.median(values))
            for key, samples in run.samples.items()
            if key in active
            and (values := [r for t, r in samples if at - RSSI_WINDOW_SECONDS <= t <= at])
        }
        if heard:
            yield heard
        at += ACCURACY_STEP_SECONDS


def _without(
    plan: Floorplan, run: CalibrationRun, runs: Sequence[CalibrationRun]
) -> Floorplan | None:
    """Return the plan with the tracker's values from its other runs, None when there are none."""
    others = [
        r
        for r in runs
        if r is not run and r.tracker == run.tracker and setup_matches(r, plan) is not False
    ]
    try:
        fit = fit_tracker(plan, others, run.tracker)
    except CalibrationError:
        return None
    pairs = {key: {run.tracker: value["new"]} for key, value in fit["pairs"].items()}
    return with_calibration(plan, None, {run.tracker: fit["ref_power"]["new"]}, {}, pairs)


def check(plan: Floorplan, run: CalibrationRun) -> dict[str, Any] | None:
    """Return the median error of the run's positions in metres and the share in the right room.

    The run is placed on its own level. None when nothing in it gives a position.
    """
    tracker = plan.tracker(run.tracker)
    assert tracker is not None
    level = plan.floor(run.floor or plan.floor_list[0].key).elevation
    on_level = plan.on_level(level)
    active = {s.key for s in plan.scanners if not s.paused}
    truth = on_level.room_of(run.x, run.y)
    at: Point | None = None
    errors: list[float] = []
    right = 0
    for heard in _windows(run, active):
        measurements = measurements_of(
            plan, tracker, heard, level, at, strict=len(plan.levels) == 1
        )[0]
        if (point := trilaterate(measurements, on_level, plan.extent)) is None:
            continue
        at = point
        errors.append(math.hypot(point[0] - run.x, point[1] - run.y))
        right += on_level.room_of(*point) == truth
    if not errors:
        return None
    return {
        "error": round(statistics.median(errors), 2),
        "room": round(right / len(errors), 2),
    }


def accuracy(plan: Floorplan, runs: Sequence[CalibrationRun]) -> dict[str, Any]:
    """Return the error of every finished run that fits the scanners as they stand, and their median.

    independent tells whether other runs of the tracker gave its values; only
    those runs go into the median.
    """
    result: dict[str, dict[str, Any]] = {}
    for run in runs:
        if run.running or plan.tracker(run.tracker) is None or setup_matches(run, plan) is False:
            continue
        held_out = _without(plan, run, runs)
        found = check(held_out or plan, run)
        if found is not None:
            result[run.id] = {**found, "independent": held_out is not None}
    independent = [r["error"] for r in result.values() if r["independent"]]
    return {
        "runs": result,
        "median": round(statistics.median(independent), 2) if independent else None,
        "independent": len(independent),
    }


def _parts(plan: Floorplan, runs: Sequence[CalibrationRun]) -> list[list[CalibrationRun]]:
    """Return the runs to check on in parts, those of one place always in the same one."""
    places: list[list[CalibrationRun]] = []
    for run in runs:
        if run.running or plan.tracker(run.tracker) is None or setup_matches(run, plan) is False:
            continue
        for place in places:
            first = place[0]
            near = math.hypot(first.x - run.x, first.y - run.y) <= ACCURACY_SAME_PLACE
            if near and first.floor == run.floor:
                place.append(run)
                break
        else:
            places.append([run])
    count = min(len(places), TUNE_MAX_PARTS)
    return [[run for place in places[i::count] for run in place] for i in range(count)]


def _with_values(plan: Floorplan, attenuation: float, wall_loss: float) -> Floorplan:
    settings = replace(plan.settings, attenuation=attenuation, wall_loss=wall_loss)
    return replace(plan, settings=settings)


def _errors(
    plan: Floorplan, runs: Sequence[CalibrationRun], parts: Sequence[Sequence[CalibrationRun]]
) -> dict[str, float]:
    """Return the error per run, each part placed with what the runs of the other parts give."""
    errors: dict[str, float] = {}
    for part in parts:
        held = {run.id for run in part}
        others = [run for run in runs if run.id not in held]
        try:
            fit = solve(plan, others, False)
        except CalibrationError:
            continue
        fitted = with_calibration(
            plan,
            None,
            {key: value["new"] for key, value in fit["trackers"].items()},
            {key: value["new"] for key, value in fit["scanners"].items()},
            {s: {t: v["new"] for t, v in ts.items()} for s, ts in fit["pairs"].items()},
        )
        for run in part:
            # A tracker without a run elsewhere has no values of its own to be placed with
            if run.tracker in fit["trackers"] and (found := check(fitted, run)) is not None:
                errors[run.id] = found["error"]
    return errors


def propose(
    plan: Floorplan, runs: Sequence[CalibrationRun], fit_attenuation: bool, fit_walls: bool
) -> dict[str, Any]:
    """Return the proposal of the solver, with the exponent and the wall loss chosen by metres.

    The fit in dB makes the signals match, which is not the same as placing a
    tracker well. So each pair of values is tried: every place is left out
    once, the rest gives all other values, and the runs of that place are
    placed with them. The values with the smallest mean error are proposed,
    the ones of the plan when none is clearly better. Its error tells both, in
    metres. With too few runs to check on it is None, and the fit in dB counts.
    """
    parts = _parts(plan, runs)
    now = (plan.settings.attenuation, plan.settings.wall_loss)
    before = _errors(plan, runs, parts) if fit_attenuation or fit_walls else {}
    if len(before) < TUNE_MIN_RUNS:
        return {**solve(plan, runs, fit_attenuation, fit_walls), "error": None}
    old = new = statistics.fmean(before.values())
    best = now
    for attenuation in TUNE_ATTENUATIONS if fit_attenuation else now[:1]:
        for wall_loss in TUNE_WALL_LOSSES if fit_walls else now[1:]:
            errors = _errors(_with_values(plan, attenuation, wall_loss), runs, parts)
            # Only the same runs compare
            if errors.keys() == before.keys():
                mean = statistics.fmean(errors.values())
                if mean < new:
                    new, best = mean, (attenuation, wall_loss)
    if new > old * (1 - TUNE_MIN_GAIN):
        new, best = old, now
    result = solve(_with_values(plan, *best), runs, False)
    result["rms"]["old"] = solve(plan, runs, False)["rms"]["old"]
    return {
        **result,
        "attenuation": {"old": now[0], "new": best[0]} if fit_attenuation else None,
        "wall_loss": {"old": now[1], "new": best[1]} if fit_walls else None,
        "error": {"old": round(old, 2), "new": round(new, 2), "runs": len(before)},
    }
