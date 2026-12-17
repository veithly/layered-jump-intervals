import itertools
import random
import unittest

from layered_jump_intervals import ReachReport, analyze, verify


def explicit(width, masks, jumps, start=None, end=None):
    masks = list(masks)
    if start is not None:
        masks[0] &= start
    if end is not None:
        masks[-1] &= end
    paths = [(v,) for v in range(width) if masks[0] >> v & 1]
    fronts = [masks[0]]
    for mask, (a, b) in zip(masks[1:], jumps):
        if not paths:
            break
        paths = [p + (v,) for p in paths for v in range(width)
                 if mask >> v & 1 and a <= v - p[-1] <= b]
        fronts.append(sum(1 << v for v in {p[-1] for p in paths}))
    return tuple(fronts), set(paths)


class IntervalsTests(unittest.TestCase):
    def compare(self, width, masks, jumps, start=None, end=None):
        report = analyze(width, masks, jumps, start=start, end=end)
        fronts, paths = explicit(width, masks, jumps, start, end)
        self.assertEqual(report.frontiers, fronts)
        if paths:
            self.assertIn(report.path, paths)
            self.assertIsNone(report.first_dead)
        else:
            self.assertIsNone(report.path)
            self.assertEqual(report.first_dead, len(fronts) - 1)
        self.assertTrue(verify(width, masks, jumps, report, start=start, end=end))

    def test_all_width_three_masks_with_nine_jump_pairs(self):
        jumps = ((-2, -1), (-1, 1), (0, 2))
        for masks in itertools.product(range(8), repeat=3):
            for dj in itertools.product(jumps, repeat=2):
                self.compare(3, masks, dj)

    def test_seeded_paths_and_endpoints(self):
        rng = random.Random(16202)
        for _ in range(512):
            w = rng.randint(1, 8)
            k = rng.randint(1, 5)
            masks = [rng.randrange(1 << w) for _ in range(k)]
            jumps = [tuple(sorted((rng.randint(-w, w), rng.randint(-w, w))))
                     for _ in range(k-1)]
            start = rng.choice([None, rng.randrange(1 << w)])
            end = rng.choice([None, rng.randrange(1 << w)])
            self.compare(w, masks, jumps, start, end)

    def test_bulk_shift_boundaries(self):
        self.compare(10, [1 << 9, 0b1111111111], [(-8, -3)])
        self.compare(10, [1 << 9, 0b1111111111], [(-3, 7)])
        self.compare(10, [1, 0b1111111111], [(-10**100, 10**100)])
        self.compare(10, [1, 0b1111111111], [(10**100, 10**200)])

    def test_endpoint_clip_and_first_dead(self):
        self.assertEqual(analyze(4, [3, 6, 15], [(0, 2), (10, 100)]).first_dead, 2)
        self.assertEqual(analyze(4, [8], [], start=8, end=4).first_dead, 0)
        self.assertEqual(analyze(4, [14], [], start=13, end=7).path, (2,))

    def test_forged_frontiers_or_path_rejected(self):
        r = analyze(5, [1, 18, 24], [(0, 4), (-1, 3)])
        self.assertIsNotNone(r.path)
        for fake in (ReachReport(r.frontiers[:-1], r.path),
                     ReachReport(r.frontiers, (-1, 1, 3)),
                     ReachReport(r.frontiers, (0, 4, 3.0)),
                     ReachReport(r.frontiers, None)):
            self.assertFalse(verify(5, [1, 18, 24], [(0, 4), (-1, 3)], fake))

    def test_malformed_input(self):
        for invalid in (lambda: analyze(0, [1], []),
                        lambda: analyze(True, [1], []),
                        lambda: analyze(5, [], []),
                        lambda: analyze(5, [32], []),
                        lambda: analyze(5, [-1], []),
                        lambda: analyze(5, [1, 2], []),
                        lambda: analyze(5, [1, 2], [(1, 0)]),
                        lambda: analyze(5, [1, 2], [(0.0, 1)])):
            with self.assertRaises((ValueError, TypeError)):
                invalid()


if __name__ == "__main__":
    unittest.main()
