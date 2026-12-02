"""The position engine: RSSI to distance, weighted trilateration, smoothing, rooms, levels.

The trilateration and the time-based smoothing are ports of the card's
JavaScript; with the robust weights, the jump rule, the speed limit and the
room hysteresis off, the tests check them against its numbers.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass
import math
import statistics

from .geometry import Point, closest_on_outline
from .model import Floorplan, Opening

# At most this many scanners lose weight for contradicting the others
ROBUST_PASSES = 2
# Robust weights need this many scanners: three leave no way to tell which one is wrong
ROBUST_MIN_SCANNERS = 4


@dataclass(frozen=True, slots=True)
class Measurement:
    """A scanner's position on the plan and its distance to the tracker, in metres.

    spread is how much the tracker's height leaves the distance open, in
    metres of distance it weighs as: a near scanner high above has a distance
    on the floor that depends much on how high the tracker is carried.
    """

    x: float
    y: float
    distance: float
    spread: float = 0.0


def weight(m: Measurement) -> float:
    """Return the weight of a measurement: 1 / d², less when the height leaves its distance open."""
    return 1.0 / (max(m.distance, 0.5) ** 2 + m.spread**2)


def rssi_to_distance(
    rssi: float, ref_power: float, rssi_offset: float, attenuation: float
) -> float:
    """Return the distance in metres from the log-distance path loss model."""
    return float(10 ** ((ref_power + rssi_offset - rssi) / (10 * attenuation)))


def floor_distance(distance: float, scanner_z: float, tracker_height: float) -> float:
    """Project a line-of-sight distance onto the floor, from the height difference."""
    return math.sqrt(max(distance * distance - (scanner_z - tracker_height) ** 2, 0.0))


def floor_range(distance: float, scanner_z: float, low: float, high: float) -> tuple[float, float]:
    """Return the distance on the floor and half its range, for a tracker somewhere from low to high.

    The line of sight is projected with the smallest and the largest height
    difference the range allows; the distance is the middle of the two. A
    line shorter than the height difference no longer drops to 0 at once.
    """
    below, above = scanner_z - high, scanner_z - low
    near = 0.0 if below <= 0.0 <= above else min(abs(below), abs(above))
    far = max(abs(below), abs(above))
    longest = math.sqrt(max(distance * distance - near * near, 0.0))
    shortest = math.sqrt(max(distance * distance - far * far, 0.0))
    return (longest + shortest) / 2, (longest - shortest) / 2


def median(values: Sequence[float]) -> float:
    """Return the median of the values."""
    return float(statistics.median(values))


def _gauss_newton(
    measurements: Sequence[Measurement], weights: Sequence[float], x: float, y: float
) -> Point:
    """Minimize sum w_i (|p - p_i| - d_i)^2 from the start point x, y.

    Walls dampen the signal, so measured distances are rather too long; a
    residual that says "nearer than measured" counts a quarter. A slight
    damping keeps two scanners from being singular.
    """
    wsum = sum(weights)
    for _ in range(40):
        a11 = a12 = a22 = b1 = b2 = 0.0
        for m, w in zip(measurements, weights, strict=True):
            dx = x - m.x
            dy = y - m.y
            r = max(math.hypot(dx, dy), 1e-3)
            jx = dx / r
            jy = dy / r
            res = r - m.distance
            wi = w * 0.25 if res < 0 else w
            a11 += wi * jx * jx
            a12 += wi * jx * jy
            a22 += wi * jy * jy
            b1 += wi * jx * res
            b2 += wi * jy * res
        a11 += 1e-3 * wsum
        a22 += 1e-3 * wsum
        det = a11 * a22 - a12 * a12
        if abs(det) < 1e-12:
            break
        sx = (a22 * b1 - a12 * b2) / det
        sy = (a11 * b2 - a12 * b1) / det
        x -= sx
        y -= sy
        if math.hypot(sx, sy) < 1e-3:
            break
    return (x, y)


def _solve(measurements: Sequence[Measurement], weights: Sequence[float]) -> Point:
    """Return the weighted least-squares position, starting from the weighted centroid."""
    wsum = sum(weights)
    x = sum(m.x * w for m, w in zip(measurements, weights, strict=True)) / wsum
    y = sum(m.y * w for m, w in zip(measurements, weights, strict=True)) / wsum
    if len(measurements) > 1:
        x, y = _gauss_newton(measurements, weights, x, y)
    return (x, y)


def solve_point(measurements: Sequence[Measurement], start: Point) -> Point:
    """Return the weighted least-squares position of the measurements from the start point.

    As they are: no robust weights, no rooms. Starting near the answer keeps
    a few scanners from settling on the mirror image.
    """
    weights = [weight(m) for m in measurements]
    return _gauss_newton(measurements, weights, start[0], start[1])


def _residual(point: Point, m: Measurement) -> float:
    return abs(math.hypot(point[0] - m.x, point[1] - m.y) - m.distance)


def _rms(point: Point, measurements: Sequence[Measurement]) -> float:
    return math.sqrt(sum(_residual(point, m) ** 2 for m in measurements) / len(measurements))


def _robust_weights(
    measurements: Sequence[Measurement], weights: list[float], k: float
) -> list[float]:
    """Lower the weight of a scanner the others contradict.

    Each scanner in turn is left out and the others solved alone. The scanner
    whose circle misses the others' solution by more than k, while the others
    agree with each other at least twice as well, loses weight in proportion.
    With fewer than four scanners the others cannot agree or disagree, so
    nothing changes.
    """
    for _ in range(ROBUST_PASSES):
        worst: tuple[float, int] | None = None
        for i, m in enumerate(measurements):
            others = [o for j, o in enumerate(measurements) if j != i]
            other_weights = [w for j, w in enumerate(weights) if j != i]
            point = _solve(others, other_weights)
            miss = _residual(point, m)
            if miss > k and miss > 2 * _rms(point, others) and (worst is None or miss > worst[0]):
                worst = (miss, i)
        if worst is None:
            break
        miss, i = worst
        weights = [w * (k / miss) ** 2 if j == i else w for j, w in enumerate(weights)]
    return weights


def trilaterate(
    measurements: Sequence[Measurement],
    plan: Floorplan,
    extent: tuple[float, float] | None = None,
) -> Point | None:
    """Return the weighted least-squares position, or None without measurements.

    Weights are 1 / d^2: near scanners count more, less where the height
    leaves the distance open (weight()). With robust_residual set and
    four or more scanners, a scanner whose circle the others contradict loses
    weight, so one scanner that swings cannot drag the position. The result is
    kept in the extent (by default the plan's; for the plan of one level, pass
    the whole site's, as a level without rooms has none) and, when clamping is
    on, moved into the closest room.
    """
    if not measurements:
        return None
    weights = [weight(m) for m in measurements]
    k = plan.settings.robust_residual
    if k > 0 and len(measurements) >= ROBUST_MIN_SCANNERS:
        weights = _robust_weights(measurements, weights, k)
    x, y = _solve(measurements, weights)
    width, height = plan.extent if extent is None else extent
    x = min(max(x, 0.0), width)
    y = min(max(y, 0.0), height)
    return plan.clamp(x, y)


@dataclass(slots=True)
class _Smoothed:
    x: float
    y: float
    time: float
    # A raw position far from the shown one, waiting to be confirmed
    candidate: Point | None = None
    since: float = 0.0


class Smoother:
    """Time-based smoothing per tracker, with a jump rule and a speed limit.

    The shown position approaches the raw position with a time constant
    (smoothing_seconds), independent of how often it is computed. Moves below
    min_move around the shown position are ignored altogether. A raw position
    farther than jump_distance away is followed only once it stayed there for
    jump_confirm_seconds; meanwhile the shown position holds. Once followed,
    the step is as large as if the raw position had been followed all along,
    but never faster than max_speed. With walls on, a step passes a wall only
    through an opening that is not a closed door: otherwise it heads for the
    best door of the room, or stops before the wall.
    """

    def __init__(self) -> None:
        """Initialize the smoother."""
        self._state: dict[str, _Smoothed] = {}

    def smooth(
        self, key: str, raw: Point, now: float, plan: Floorplan, shut: Collection[Opening] = ()
    ) -> Point:
        """Return the smoothed position of the tracker for the raw position at now.

        The openings in shut are closed doors: the position does not pass them.
        """
        prev = self._state.get(key)
        if prev is None:
            self._state[key] = _Smoothed(raw[0], raw[1], now)
            return raw
        settings = plan.settings
        x, y = prev.x, prev.y
        move = math.hypot(raw[0] - prev.x, raw[1] - prev.y)
        if settings.jump_distance > 0 and move > settings.jump_distance:
            if (
                prev.candidate is None
                or math.hypot(raw[0] - prev.candidate[0], raw[1] - prev.candidate[1])
                > settings.jump_distance
            ):
                prev.candidate = raw
                prev.since = now
            if now - prev.since < settings.jump_confirm_seconds:
                return (x, y)
        prev.candidate = None
        if move > settings.min_move:
            dt = now - prev.time
            a = 1 - math.exp(-dt / max(settings.smoothing_seconds, 0.1))
            sx = a * (raw[0] - prev.x)
            sy = a * (raw[1] - prev.y)
            limit = settings.max_speed * dt
            if settings.max_speed > 0 and math.hypot(sx, sy) > limit:
                scale = limit / math.hypot(sx, sy)
                sx *= scale
                sy *= scale
            x, y = plan.move((prev.x, prev.y), (x + sx, y + sy), raw, shut)
        x, y = plan.clamp(x, y)
        prev.x, prev.y, prev.time = x, y, now
        return (x, y)

    def reset(self, key: str) -> None:
        """Forget the tracker, so the next position is taken as is."""
        self._state.pop(key, None)

    def position(self, key: str) -> Point | None:
        """Return where the tracker is shown, None when it is not."""
        state = self._state.get(key)
        return (state.x, state.y) if state is not None else None


@dataclass(slots=True)
class _RoomState:
    room: str | None
    # Whether another room (or none) is waiting to be confirmed, and which
    pending: bool = False
    candidate: str | None = None
    since: float = 0.0


class RoomTracker:
    """The room per tracker, with hysteresis.

    The first room is taken as is. Afterwards the room changes only when the
    position lay in another room for room_hold_seconds, and at least
    room_margin away from that room's walls the whole time: a position that
    hovers around a wall stays in the room it came from.
    """

    def __init__(self) -> None:
        """Initialize the tracker."""
        self._state: dict[str, _RoomState] = {}

    def room(self, key: str, x: float, y: float, now: float, plan: Floorplan) -> str | None:
        """Return the room of the tracker for the position at now."""
        room = plan.room_of(x, y)
        name = room.name if room is not None else None
        state = self._state.get(key)
        if state is None:
            self._state[key] = _RoomState(name)
            return name
        settings = plan.settings
        deep = room is None or closest_on_outline(room.corners, x, y)[1] >= settings.room_margin
        if name == state.room or not deep:
            state.pending = False
            return state.room
        if not state.pending or state.candidate != name:
            state.pending = True
            state.candidate = name
            state.since = now
        if now - state.since >= settings.room_hold_seconds:
            state.room = name
            state.pending = False
        return state.room

    def reset(self, key: str) -> None:
        """Forget the tracker, so the next room is taken as is."""
        self._state.pop(key, None)


@dataclass(frozen=True, slots=True)
class Heard:
    """What one scanner heard of a tracker, for comparing levels: where it stands and how far."""

    x: float
    y: float
    # Height above the ground of the site, in metres
    z: float
    # Line-of-sight distance from the signal, in metres
    distance: float


def misfit(point: Point, heard: Sequence[Heard], z: float) -> float:
    """Return how badly the point at the height z fits what the scanners heard.

    The weighted RMS of the misses in metres, in three dimensions; near
    scanners count more. Unlike the trilateration, a miss that says "nearer
    than heard" counts in full: the wrong level leans on exactly that.
    """
    total = wsum = 0.0
    for h in heard:
        line = math.sqrt(math.hypot(point[0] - h.x, point[1] - h.y) ** 2 + (h.z - z) ** 2)
        res = line - h.distance
        w = 1.0 / max(h.distance, 0.5) ** 2
        total += w * res * res
        wsum += w
    return math.sqrt(total / wsum)


# Without stairs on the way, another level is taken after this many times the hold time
STAIRS_OVERRIDE = 6


@dataclass(slots=True)
class _LevelState:
    level: float
    candidate: float | None = None
    since: float = 0.0
    # Where the tracker was shown when the candidate came up: on the old
    # level, before the signals of the new one pulled it elsewhere
    origin: Point | None = None


class LevelTracker:
    """The level (the floors at one elevation) per tracker, with hysteresis.

    The first level is the one that fits best. Afterwards another level is
    taken once it fitted better by floor_margin for floor_hold_seconds. With
    stairs_only and stairs joining the two levels, the tracker must have been
    shown at such stairs when the other level came up, or be shown there now;
    held STAIRS_OVERRIDE times as long, the level changes anyway, so a tracker
    that took the stairs unseen does not stay below.
    """

    def __init__(self) -> None:
        """Initialize the tracker."""
        self._state: dict[str, _LevelState] = {}

    def level(
        self,
        key: str,
        fits: dict[float, float],
        now: float,
        plan: Floorplan,
        at: Point | None,
    ) -> float:
        """Return the level of the tracker from how well each level fits, at now.

        at is where the tracker is shown on its current level.
        """
        best = min(fits, key=lambda level: fits[level])
        state = self._state.get(key)
        if state is None:
            self._state[key] = _LevelState(best)
            return best
        settings = plan.settings
        current = state.level
        if (
            best == current
            or current not in fits
            or fits[best] + settings.floor_margin >= fits[current]
        ):
            state.candidate = None
            return current
        if state.candidate != best:
            state.candidate = best
            state.since = now
            state.origin = at
        held = now - state.since
        if held < settings.floor_hold_seconds:
            return current
        if (
            settings.stairs_only
            and held < STAIRS_OVERRIDE * settings.floor_hold_seconds
            and not _stairs_reached(plan, current, best, state.origin)
            and not _stairs_reached(plan, current, best, at)
        ):
            return current
        state.level = best
        state.candidate = None
        return best

    def current(self, key: str) -> float | None:
        """Return the tracker's level, None before the first."""
        state = self._state.get(key)
        return state.level if state is not None else None

    def reset(self, key: str) -> None:
        """Forget the tracker, so the next level is taken as is."""
        self._state.pop(key, None)


def _stairs_reached(plan: Floorplan, a: float, b: float, at: Point | None) -> bool:
    """Return whether the way from level a to level b is open at the point.

    Open where the plan has no stairs joining the two levels, or at such stairs.
    """
    below = {f.key for f in plan.floor_list if f.elevation == a}
    above = {f.key for f in plan.floor_list if f.elevation == b}
    stairs = [s for s in plan.stairs if {s.floor, s.to} & below and {s.floor, s.to} & above]
    if not stairs:
        return True
    return at is not None and any(s.near(*at) for s in stairs)
