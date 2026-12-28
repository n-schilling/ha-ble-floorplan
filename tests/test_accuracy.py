"""The error of the positions in metres, and the values chosen by it."""

from __future__ import annotations

from dataclasses import replace

import pytest

from custom_components.ble_floorplan.accuracy import accuracy, propose
from custom_components.ble_floorplan.calibration import CalibrationRun
from custom_components.ble_floorplan.model import Floorplan
from custom_components.ble_floorplan.solver import CalibrationError

from . import make_plan, synthetic_run

OFFSETS = {"living": 1.0, "kitchen": -1.0, "bedroom": 0.0}
PLACES = ((2.0, 2.0), (7.0, 3.0), (3.0, 4.0), (8.0, 1.5))


def _plan(attenuation: float = 3.0, wall_loss: float = 0.0) -> Floorplan:
    return make_plan(settings={"attenuation": attenuation, "wall_loss": wall_loss})


def _runs(plan: Floorplan, attenuation: float = 3.0) -> list[CalibrationRun]:
    return [
        synthetic_run(plan, f"r{i}", "tag", x, y, -58.0, OFFSETS, attenuation, count=20)
        for i, (x, y) in enumerate(PLACES)
    ]


def test_error_in_metres() -> None:
    """Runs that follow the model are placed close to the truth, each with the values of the others."""
    plan = _plan()
    result = accuracy(plan, _runs(plan))
    assert result["independent"] == len(PLACES)
    assert set(result["runs"]) == {"r0", "r1", "r2", "r3"}
    assert all(r["independent"] and 0 <= r["room"] <= 1 for r in result["runs"].values())
    assert result["median"] < 1.0
    # The wrong exponent shows in metres
    assert accuracy(_plan(attenuation=1.5), _runs(plan))["median"] > result["median"]


def test_only_run_is_marked() -> None:
    """The only run of a tracker has the saved values to go by: marked, and not in the median."""
    plan = _plan()
    result = accuracy(plan, _runs(plan)[:1])
    assert result["runs"]["r0"]["independent"] is False
    assert (result["median"], result["independent"]) == (None, 0)


def test_what_is_left_out() -> None:
    """A run still going, of a tracker gone, of another setup, or without a position gives no error."""
    plan = _plan()
    run = _runs(plan)[0]
    runs = [
        replace(run, id="going", duration=None),
        replace(run, id="gone", tracker="nobody"),
        replace(run, id="moved", scanners={"living": (0.0, 0.0, 0.0)}),
        replace(run, id="silent", samples={}),
        # Beyond max_distance of every scanner
        replace(run, id="far", samples={k: [(1.0, -126.0)] for k in run.samples}),
    ]
    assert accuracy(plan, runs)["runs"] == {}
    assert accuracy(plan, []) == {"runs": {}, "median": None, "independent": 0}


def test_chosen_by_metres() -> None:
    """The exponent the runs were made with places them best and is proposed, with both errors."""
    plan = _plan(attenuation=1.5, wall_loss=6.0)
    proposal = propose(plan, _runs(plan), True, True)
    assert proposal["attenuation"] == {"old": 1.5, "new": 3.0}
    assert proposal["wall_loss"] == {"old": 6.0, "new": 0.0}
    assert proposal["error"]["runs"] == len(PLACES)
    assert proposal["error"]["new"] < proposal["error"]["old"]
    assert proposal["rms"]["new"] < proposal["rms"]["old"]
    assert proposal["trackers"]["tag"]["new"] == pytest.approx(-58.0, abs=0.2)


def test_only_what_is_asked_for() -> None:
    """The value not asked for stays, and without a question for either nothing is checked."""
    plan = _plan(attenuation=1.5)
    proposal = propose(plan, _runs(plan), True, False)
    assert proposal["attenuation"]["new"] == 3.0
    assert proposal["wall_loss"] is None
    assert propose(plan, _runs(plan), False, False)["error"] is None


def test_current_values_stay_without_a_clear_gain() -> None:
    """Values that already place the runs well are kept."""
    plan = _plan()
    proposal = propose(plan, _runs(plan), True, True)
    assert proposal["attenuation"] == {"old": 3.0, "new": 3.0}
    assert proposal["wall_loss"] == {"old": 0.0, "new": 0.0}
    assert proposal["error"]["new"] == proposal["error"]["old"]


def test_too_few_places() -> None:
    """Runs of one place are left out together, so they cannot check each other: the fit in dB counts."""
    plan = _plan()
    run = _runs(plan)[0]
    same = [replace(run, id=f"s{i}", x=run.x + i / 10) for i in range(4)]
    others = [*_runs(plan, 2.8)[1:3], replace(run, id="going", duration=None)]
    proposal = propose(plan, others, True, False)
    assert proposal["error"] is None
    assert proposal["attenuation"]["new"] == 2.8
    with pytest.raises(CalibrationError):
        propose(plan, same, True, True)
