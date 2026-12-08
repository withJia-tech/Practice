"""Tests for report.worst: the release question is the LOWER path rate.

Two plausible meanings of "success rate" give different numbers on the same
attempts:

* pooled       - confirmed / attempted over every attempt on both paths
                 ("what fraction of all attempts succeeded?")
* worst path   - per-path totals first, then the lower of the two rates
                 ("what fraction succeeded on the less reliable path?")

The release question asks for the second.  A third plausible mistake,
the minimum over individual *batch* rates, depends on how the collector
packaged the attempts.  The fixtures below are chosen so that each wrong
meaning gives a different answer from the right one, and the tests check
that, so a later edit cannot swap in a fixture that fails to tell them
apart (such as the public case where both paths sit at 3/4).
"""

import copy
import itertools
import random
import unittest
from fractions import Fraction

from report import PATHS, worst


# Wrong meanings, kept only to prove the fixtures discriminate.
def pooled(batches):
    return Fraction(sum(b[1] for b in batches), sum(b[2] for b in batches))


def min_per_batch(batches):
    return min(Fraction(ok, n) for _, ok, n in batches if n)


# Smallest healthy-looking report that hides a failing path (worked by hand):
# keyboard 9/9 = 100 %, touch 0/1 = 0 %  ->  pooled 9/10 = 90 %, worst 0.
HIDDEN_FAILURE = [("keyboard", 9, 9), ("touch", 0, 1)]

# Same attempts as public case 1, with touch 1/2 split into a timeout batch
# and a confirmed batch, so per-batch minimum gives 0 and pooled gives 91/102.
SPLIT = [("touch", 0, 1), ("keyboard", 90, 100), ("touch", 1, 1)]


class TheTwoMeaningsDisagree(unittest.TestCase):
    def test_fixtures_actually_discriminate(self):
        # Guard on the test itself: if these ever coincide, the fixture
        # has stopped testing anything.
        self.assertEqual(pooled(HIDDEN_FAILURE), Fraction(9, 10))
        self.assertNotEqual(pooled(HIDDEN_FAILURE), 0)
        self.assertEqual(pooled(SPLIT), Fraction(91, 102))
        self.assertEqual(min_per_batch(SPLIT), 0)

    def test_healthy_pool_cannot_hide_a_failing_path(self):
        self.assertEqual(worst(HIDDEN_FAILURE), Fraction(0))

    def test_reports_whichever_path_is_worse(self):
        # Not hard-wired to touch: keyboard is the weak path here.
        self.assertEqual(worst([("touch", 9, 9), ("keyboard", 1, 2)]),
                         Fraction(1, 2))

    def test_split_batch_is_not_judged_batch_by_batch(self):
        self.assertEqual(worst(SPLIT), Fraction(1, 2))

    def test_equal_rates(self):
        self.assertEqual(worst([("touch", 3, 4), ("keyboard", 6, 8)]),
                         Fraction(3, 4))


class PackagingDoesNotMatter(unittest.TestCase):
    """Same underlying attempts, different batches or order -> same answer."""

    @staticmethod
    def split(path, ok, n, rng):
        """Cut one path's attempts into random batches (some may be empty)."""
        cuts = sorted(rng.randint(0, n) for _ in range(rng.randint(0, 4)))
        sizes = [b - a for a, b in zip([0] + cuts, cuts + [n])]
        rng.shuffle(sizes)
        out, left = [], ok
        for i, size in enumerate(sizes):
            rest = sum(sizes[i + 1:])
            take = rng.randint(max(0, left - rest), min(size, left))
            out.append((path, take, size))
            left -= take
        assert left == 0
        return out

    def test_all_orders_of_the_split_fixture(self):
        for order in itertools.permutations(SPLIT):
            self.assertEqual(worst(list(order)), Fraction(1, 2), order)

    def test_random_splits_and_shuffles(self):
        rng = random.Random(9)
        for _ in range(500):
            totals = {}
            for p in PATHS:
                n = rng.randint(1, 30)
                totals[p] = (rng.randint(0, n), n)
            expected = min(Fraction(ok, n) for ok, n in totals.values())
            batches = [b for p, (ok, n) in totals.items()
                       for b in self.split(p, ok, n, rng)]
            rng.shuffle(batches)
            self.assertEqual(worst(batches), expected, (totals, batches))

    def test_accepts_any_iterable_once(self):
        self.assertEqual(worst(iter(HIDDEN_FAILURE)), 0)
        self.assertEqual(worst(tuple(SPLIT)), Fraction(1, 2))


class EvidenceVersusNoEvidence(unittest.TestCase):
    def test_measured_zero_is_zero_not_none(self):
        result = worst([("keyboard", 0, 2), ("touch", 1, 1)])
        self.assertIsNotNone(result)
        self.assertEqual(result, 0)
        self.assertIsInstance(result, Fraction)

    def test_none_when_a_path_has_no_attempts(self):
        for rows in ([], [("keyboard", 1, 1)], [("touch", 0, 3)],
                     [("keyboard", 1, 1), ("touch", 0, 0)],
                     [("touch", 0, 0), ("keyboard", 0, 0)]):
            self.assertIsNone(worst(rows), rows)

    def test_timeout_stays_in_the_denominator(self):
        # A timed-out attempt arrives as attempted but not confirmed.
        confirmed_only = [("keyboard", 5, 5), ("touch", 1, 1)]
        with_timeout = confirmed_only + [("touch", 0, 1)]
        self.assertEqual(worst(confirmed_only), 1)
        self.assertEqual(worst(with_timeout), Fraction(1, 2))

    def test_exact_fraction_not_float(self):
        result = worst([("keyboard", 2, 3), ("touch", 3, 3)])
        self.assertIsInstance(result, Fraction)
        self.assertEqual(result, Fraction(2, 3))


class Validation(unittest.TestCase):
    def assertRejects(self, rows):
        with self.assertRaises(ValueError, msg=repr(rows)):
            worst(rows)

    def test_unknown_or_miscased_path(self):
        for path in ["mouse", "Touch", "keyboard ", "", None]:
            self.assertRejects([(path, 1, 1)])

    def test_boolean_counts(self):
        for row in [("touch", True, 1), ("touch", 0, True),
                    ("touch", False, 1), ("touch", False, False)]:
            self.assertRejects([row])

    def test_non_integer_counts(self):
        for row in [("touch", 1.0, 1), ("touch", 1, 2.0), ("touch", "1", 1)]:
            self.assertRejects([row])

    def test_impossible_counts(self):
        for row in [("touch", 2, 1), ("touch", -1, 1), ("touch", 0, -1)]:
            self.assertRejects([row])

    def test_bad_batch_after_good_ones(self):
        self.assertRejects([("keyboard", 1, 1), ("touch", 1, 1),
                            ("touch", 2, 1)])

    def test_input_not_modified(self):
        rows = copy.deepcopy(SPLIT)
        worst(rows)
        self.assertEqual(rows, SPLIT)


class KnownLimits(unittest.TestCase):
    """What the number cannot tell a release reviewer (documented, not fixed)."""

    def test_rate_does_not_carry_its_sample_size(self):
        # Fraction(1, 2) == Fraction(500, 1000): two attempts and a thousand
        # attempts produce the same report.  Report counts alongside the rate.
        tiny = worst([("keyboard", 99, 100), ("touch", 1, 2)])
        large = worst([("keyboard", 99, 100), ("touch", 500, 1000)])
        self.assertEqual(tiny, large)
        self.assertEqual(tiny.denominator, 2)


if __name__ == "__main__":
    unittest.main()
