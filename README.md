# Layered Jump Intervals

Find a path through moving obstacles on a finite integer line, or give an
exact infeasibility certificate. Each layer has its own allowed-position
mask. Each transition has its own inclusive interval of signed jumps:
subtract the old position from the new one. Optional start and end masks
restrict the endpoints.

    >>> from layered_jump_intervals import analyze, verify
    >>> # Positions 0 or 1, then only 2, then only 4.
    >>> r = analyze(5, [0b00011, 0b00100, 0b10000], [(1, 3), (2, 2)])
    >>> r.path
    (0, 2, 4)
    >>> verify(5, [3, 4, 16], [(1, 3), (2, 2)], r)
    True
    >>> failure = analyze(6, [1, 4, 32], [(0, 2), (-1, 1)])
    >>> failure.frontiers, failure.first_dead, failure.path
    ((1, 4, 0), 2, None)

A bit at index i means position i. Reachability is propagated by taking
the union of integer translations over the jump interval and intersecting
with the next layer. Doubling a contiguous range requires one shift and
OR, so a transition uses logarithmically many whole-mask operations
rather than one shift for each jump. The algorithm handles negative and
positive jumps without clipping away positions that may return during the
bulk shift. Trace storage is proportional to the number of visited layers
times the width in bits. Use bounded widths.

A certificate gives the exact reachable masks through the first dead
layer, or an entire path with the masks. The verifier recomputes the
masks with direct interval unions from individual active positions rather
than the doubling trick, then checks the path. It is exact but can be
slower on wide, dense layers. This library handles fixed chronological
layers, not a shortest path in a static graph.

Python 3.10 or newer, no dependencies. Run python -B -m unittest and
python -B -m doctest README.md. MIT licensed.
