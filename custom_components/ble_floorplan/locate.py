"""From the signals of a tracker to its measurements: distances per scanner, on a level of the plan.

Nothing here keeps a state: the coordinator uses it for the live positions,
accuracy.py to place the calibration runs again.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any

from .const import RSSI_SCATTER_DB
from .engine import Measurement, floor_distance, floor_range, rssi_to_distance
from .geometry import Point
from .model import Floorplan, Tracker


@dataclass(frozen=True, slots=True)
class Reading:
    """What one scanner contributes to a tracker."""

    # Median RSSI of the window in dBm, None when the scanner does not see the tracker
    rssi: float | None
    # Distance on the floor in metres, None when not seen
    distance: float | None
    # Whether it went into the trilateration (seen and within max_distance)
    used: bool
    # How much the tracker's height leaves the distance open, as weighed (m)
    spread: float = 0.0

    def as_dict(self) -> dict[str, Any]:
        """Return the reading for the card."""
        return {"rssi": self.rssi, "distance": self.distance, "used": self.used}


def lines_of(
    plan: Floorplan,
    tracker: Tracker,
    heard: dict[str, float],
    level: float,
    at: Point | None = None,
) -> dict[str, float]:
    """Return per scanner the line-of-sight distance, were the tracker on the level.

    Each ceiling between the scanner's level and that one weakened the
    signal by floor_loss, each wall between the scanner and at (where the
    tracker was last measured) by wall_loss; that much is added back
    before the distance.
    """
    settings = plan.settings
    level_plan = plan.on_level(level)
    ref_power = plan.ref_power(tracker)
    lines: dict[str, float] = {}
    for key, rssi in heard.items():
        scanner = plan.scanner(key)
        assert scanner is not None
        offset = scanner.rssi_offset + plan.pair_offset(key, tracker.key)
        loss = settings.floor_loss * plan.ceilings(scanner, level)
        if at is not None:
            loss += settings.wall_loss * level_plan.walls_between((scanner.x, scanner.y), at)
        lines[key] = rssi_to_distance(rssi + loss, ref_power, offset, settings.attenuation)
    return lines


def measurements_of(
    plan: Floorplan,
    tracker: Tracker,
    heard: dict[str, float],
    level: float,
    at: Point | None,
    strict: bool,
) -> tuple[list[Measurement], dict[str, Reading], str | None]:
    """Return the measurements on the level, the readings and the nearest scanner.

    strict compares the distance on the floor with max_distance, else the
    distance in a straight line.
    """
    settings = plan.settings
    measurements: list[Measurement] = []
    readings: dict[str, Reading] = {}
    nearest: str | None = None
    nearest_distance = float("inf")
    heights = plan.height_range(tracker)
    # Metres of distance the RSSI leaves open per metre: what the height's share is weighed against
    scatter = RSSI_SCATTER_DB * math.log(10) / (10 * settings.attenuation)
    for key, line in lines_of(plan, tracker, heard, level, at).items():
        scanner = plan.scanner(key)
        assert scanner is not None
        spread = 0.0
        if heights is None:
            distance = floor_distance(line, plan.scanner_height(scanner), level + tracker.height)
        else:
            distance, half = floor_range(
                line, plan.scanner_height(scanner), level + heights[0], level + heights[1]
            )
            spread = half / scatter
        used = (distance if strict else line) <= settings.max_distance
        readings[key] = Reading(heard[key], distance, used, spread)
        if used:
            measurements.append(Measurement(scanner.x, scanner.y, distance, spread))
            if distance < nearest_distance:
                nearest_distance = distance
                nearest = key
    return measurements, readings, nearest
