"""Exact bounded-integer motion through time-varying finite masks."""

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True, slots=True)
class ReachReport:
    """Exact reachable masks, stopping at the first zero, plus a valid path."""

    frontiers: tuple[int, ...]
    path: tuple[int, ...] | None

    @property
    def first_dead(self) -> int | None:
        """Index of the first empty frontier, or None for a feasible path."""
        if self.frontiers and self.frontiers[-1] == 0:
            return len(self.frontiers) - 1
        return None


def _integer(value: object) -> int:
    if type(value) is not int:
        raise TypeError("states, masks and jump endpoints must be integers")
    return value


def _mask(value: int, width: int) -> int:
    _integer(value)
    if value < 0 or value.bit_length() > width:
        raise ValueError("a position mask exceeds the line")
    return value


def _inputs(
    width: int,
    allowed: Iterable[int],
    leaps: Iterable[tuple[int, int]],
    start: int | None,
    end: int | None,
) -> tuple[tuple[int, ...], tuple[tuple[int, int], ...], int]:
    _integer(width)
    if width <= 0:
        raise ValueError("width must be positive")
    layers = [_mask(bits, width) for bits in allowed]
    if not layers:
        raise ValueError("at least one layer is required")
    jumps = []
    for a, b in leaps:
        _integer(a)
        _integer(b)
        if a > b:
            raise ValueError("a jump interval is reversed")
        jumps.append((max(a, 1 - width), min(b, width - 1)))
    if len(jumps) != len(layers) - 1:
        raise ValueError("the number of jumps must be one less than the layers")
    if start is not None:
        layers[0] &= _mask(start, width)
    if end is not None:
        layers[-1] &= _mask(end, width)
    return tuple(layers), tuple(jumps), (1 << width) - 1


def _dilate(bits: int, lo: int, hi: int, line: int) -> int:
    """Union all translated masks for offsets lo..hi in logarithmic shifts."""
    if not bits or lo > hi:
        return 0
    span = hi - lo + 1
    run = 1
    while 2 * run <= span:
        bits |= bits << run
        run *= 2
    if run != span:
        bits |= bits << (span - run)
    # Intermediate bits are not clipped: a final negative shift may re-enter.
    shifted = bits << lo if lo >= 0 else bits >> -lo
    return shifted & line


def _least(bits: int) -> int:
    return (bits & -bits).bit_length() - 1


def _segment(lo: int, hi: int, width: int) -> int:
    lo, hi = max(0, lo), min(width - 1, hi)
    if lo > hi:
        return 0
    return (1 << (hi + 1)) - (1 << lo)


def analyze(
    width: int,
    allowed: Iterable[int],
    jumps: Iterable[tuple[int, int]],
    *,
    start: int | None = None,
    end: int | None = None,
) -> ReachReport:
    """Find a path or certify the earliest dead layer.

    Bit i represents position i. At transition j the displacement
    (next position minus current position) must fall in jumps[j].
    """
    layers, jumps, line = _inputs(width, allowed, jumps, start, end)
    current = layers[0]
    seen = [current]
    for layer, (lo, hi) in zip(layers[1:], jumps):
        if not current:
            break
        current = _dilate(current, lo, hi, line) & layer
        seen.append(current)
    if not current:
        return ReachReport(tuple(seen), None)
    point = _least(current)
    path = [point]
    for previous, (lo, hi) in zip(reversed(seen[:-1]), reversed(jumps)):
        options = previous & _segment(point - hi, point - lo, width)
        assert options
        point = _least(options)
        path.append(point)
    return ReachReport(tuple(seen), tuple(reversed(path)))


def verify(
    width: int,
    allowed: Iterable[int],
    jumps: Iterable[tuple[int, int]],
    report: ReachReport,
    *,
    start: int | None = None,
    end: int | None = None,
) -> bool:
    """Replay the claimed masks by direct interval unions, and check the path."""
    layers, jumps, _ = _inputs(width, allowed, jumps, start, end)
    current = layers[0]
    seen = [current]
    for layer, (lo, hi) in zip(layers[1:], jumps):
        if not current:
            break
        bits, union = current, 0
        while bits:
            j = _least(bits)
            bits &= bits - 1
            union |= _segment(j + lo, j + hi, width)
        current = union & layer
        seen.append(current)
    if report.frontiers != tuple(seen):
        return False
    if current == 0:
        return report.path is None
    p = report.path
    if p is None or len(p) != len(layers):
        return False
    if any(type(j) is not int or j < 0 or j >= width or not (mask >> j) & 1
           for j, mask in zip(p, layers)):
        return False
    return all(lo <= b - a <= hi for a, b, (lo, hi) in zip(p, p[1:], jumps))
