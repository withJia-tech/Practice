"""Regression + invariant tests for decision.assess (Challenge 21)."""
import random
import unittest

from decision import assess


def mae(predicted, actual):
    return sum(abs(p - a) for p, a in zip(predicted, actual)) / len(actual)


class TestAssess(unittest.TestCase):
    def test_retained_failing_fixture(self):
        # Starter returned (1, 1, 0): it scored the prediction, not the consequence.
        self.assertEqual(assess([2, 1], [1, 5]), (1, 5, 4))

    def test_actual_shift_discriminates_bug(self):
        # Starter gave (1, 1, -100) here: negative regret is impossible.
        self.assertEqual(assess([2, 1], [101, 105]), (1, 105, 4))

    def test_invariants_random(self):
        rng = random.Random(21)
        for _ in range(2000):
            n = rng.randint(1, 6)
            p = [rng.randint(0, 990) for _ in range(n)]
            a = [rng.randint(0, 990) for _ in range(n)]
            c, r, g = assess(p, a)
            self.assertEqual(c, p.index(min(p)))          # first lowest prediction
            self.assertEqual(r, a[c])                     # realized = actual of choice
            self.assertGreaterEqual(g, 0)                 # regret >= 0
            self.assertEqual(g, r - min(a))
            self.assertEqual(assess([x + 10 for x in p], a), (c, r, g))
            self.assertEqual(assess(p, [x + 10 for x in a]), (c, r + 10, g))

    def test_accuracy_and_regret_diverge(self):
        actual = [1, 5]
        self.assertEqual((mae([2, 1], actual), assess([2, 1], actual)[2]), (2.5, 4))
        self.assertEqual((mae([100, 101], actual), assess([100, 101], actual)[2]), (97.5, 0))
        # Stretch: different error, same decision and regret as the candidate.
        self.assertEqual((mae([1, 6], actual), assess([1, 6], actual)), (0.5, (0, 1, 0)))


if __name__ == "__main__":
    unittest.main()
