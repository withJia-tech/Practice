"""Acceptance tests for split_cases (criteria 1-4)."""

import copy
import unittest

from split_cases import split_cases

ROWS = [("a", "s1"), ("b", "s2"), ("c", "s1"), ("d", "s3")]


class Partitioning(unittest.TestCase):
    # Criterion 1: whole sessions only.
    def test_requested_sessions_go_entirely_to_test(self):
        dev, test = split_cases(ROWS, {"s1"})
        self.assertEqual(test, [("a", "s1"), ("c", "s1")])
        self.assertEqual(dev, [("b", "s2"), ("d", "s3")])

    def test_no_session_on_both_sides(self):
        for chosen in [set(), {"s1"}, {"s2"}, {"s1", "s3"}, {"s1", "s2", "s3"}]:
            dev, test = split_cases(ROWS, chosen)
            self.assertFalse({s for _, s in dev} & {s for _, s in test})
            self.assertEqual({s for _, s in test}, chosen)

    # Criterion 2: order preserved, every case exactly once.
    def test_order_preserved_and_complete(self):
        rows = [("e", "s2"), ("a", "s1"), ("z", "s2"), ("b", "s1")]
        dev, test = split_cases(rows, {"s2"})
        self.assertEqual(test, [("e", "s2"), ("z", "s2")])
        self.assertEqual(dev, [("a", "s1"), ("b", "s1")])
        self.assertCountEqual(dev + test, rows)

    def test_deterministic(self):
        self.assertEqual(split_cases(ROWS, {"s2"}), split_cases(ROWS, {"s2"}))

    # Criterion 4: edge selections, no mutation.
    def test_empty_input(self):
        self.assertEqual(split_cases([], set()), ([], []))

    def test_all_development(self):
        self.assertEqual(split_cases(ROWS, set()), (ROWS, []))

    def test_all_test(self):
        self.assertEqual(split_cases(ROWS, {"s1", "s2", "s3"}), ([], ROWS))

    def test_inputs_not_modified(self):
        rows, chosen = copy.deepcopy(ROWS), {"s1"}
        dev, test = split_cases(rows, chosen)
        self.assertEqual(rows, ROWS)
        self.assertEqual(chosen, {"s1"})
        dev.append(("x", "s9"))  # returned lists must not alias the input
        self.assertEqual(rows, ROWS)

    def test_frozenset_accepted(self):
        self.assertEqual(split_cases(ROWS, frozenset({"s3"}))[1], [("d", "s3")])


class Validation(unittest.TestCase):
    # Criterion 3: malformed input and unknown sessions raise ValueError.
    def assertRejects(self, rows, chosen):
        with self.assertRaises(ValueError):
            split_cases(rows, chosen)

    def test_unknown_test_session(self):
        self.assertRejects(ROWS, {"s9"})
        self.assertRejects([], {"s1"})

    def test_rows_must_be_list(self):
        self.assertRejects(tuple(ROWS), set())
        self.assertRejects(None, set())

    def test_rows_must_be_two_item_tuples(self):
        self.assertRejects([["a", "s1"]], set())
        self.assertRejects([("a",)], set())
        self.assertRejects([("a", "s1", "x")], set())

    def test_ids_must_be_nonblank_strings(self):
        for bad in ["", "   ", None, 1]:
            self.assertRejects([(bad, "s1")], set())
            self.assertRejects([("a", bad)], set())

    def test_case_ids_unique(self):
        self.assertRejects([("a", "s1"), ("a", "s2")], set())

    def test_test_sessions_must_be_set(self):
        for bad in [["s1"], ("s1",), "s1", None, {"s1": 1}]:
            self.assertRejects(ROWS, bad)

    def test_test_session_ids_nonblank_strings(self):
        for bad in ["", "  ", 1, None]:
            self.assertRejects(ROWS, {bad})


if __name__ == "__main__":
    unittest.main()
