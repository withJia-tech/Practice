"""Contract tests for phase 3 (reveal the first k turns of unseen sessions)."""

import copy
import unittest
from dataclasses import replace

from phase3 import (PREDICTORS, RevealedTurn, Turn, check_reveal, load_frozen,
                    make_turns, reveal_first_k)


class Data(unittest.TestCase):
    def test_deterministic(self):
        self.assertEqual(make_turns(seed=3), make_turns(seed=3))

    def test_turns_numbered_from_zero(self):
        by = {}
        for r in make_turns():
            by.setdefault(r.session_id, []).append(r.turn)
        self.assertTrue(all(ns == list(range(len(ns))) for ns in by.values()))

    def test_intent_can_change_within_a_session(self):  # D4
        rows = make_turns()
        multi = {r.session_id for r in rows
                 if len({x.intent for x in rows if x.session_id == r.session_id}) > 1}
        self.assertTrue(multi)

    def test_no_shift_means_one_intent_per_session(self):
        rows = make_turns(shift_prob=0.0)
        for s in {r.session_id for r in rows}:
            self.assertEqual(len({r.intent for r in rows if r.session_id == s}), 1)

    def test_frozen_sessions_exist(self):
        frozen = load_frozen()
        self.assertEqual(len(frozen), 12)
        self.assertLessEqual(frozen, {r.session_id for r in make_turns()})


class Reveal(unittest.TestCase):
    def setUp(self):
        self.rows = make_turns()
        self.frozen = load_frozen()

    def test_contract_holds_for_each_k(self):
        for k in (0, 1, 2, 3):
            parts = reveal_first_k(self.rows, self.frozen, k)
            self.assertEqual(check_reveal(*parts, k), [], f"k={k}")

    def test_every_test_turn_once(self):
        train, revealed, targets = reveal_first_k(self.rows, self.frozen, 2)
        test_ids = {r.case_id for r in self.rows if r.session_id in self.frozen}
        got = [r.case_id for r in revealed] + [t.case_id for t in targets]
        self.assertEqual(sorted(got), sorted(test_ids))
        self.assertEqual(len(train) + len(got), len(self.rows))

    def test_revealed_has_no_label(self):  # D4
        _, revealed, _ = reveal_first_k(self.rows, self.frozen, 1)
        self.assertTrue(revealed)
        self.assertTrue(all(isinstance(r, RevealedTurn) for r in revealed))
        self.assertFalse(any(hasattr(r, "intent") for r in revealed))

    def test_k_zero_reveals_nothing(self):
        _, revealed, targets = reveal_first_k(self.rows, self.frozen, 0)
        self.assertEqual(revealed, [])
        self.assertEqual({t.session_id for t in targets}, self.frozen)

    def test_order_preserved(self):
        _, _, targets = reveal_first_k(self.rows, self.frozen, 1)
        pos = {r.case_id: i for i, r in enumerate(self.rows)}
        idx = [pos[t.case_id] for t in targets]
        self.assertEqual(idx, sorted(idx))

    def test_inputs_not_modified(self):
        rows, frozen = copy.deepcopy(self.rows), set(self.frozen)
        reveal_first_k(rows, frozen, 1)
        self.assertEqual(rows, self.rows)
        self.assertEqual(frozen, self.frozen)

    def test_rejects_bad_k(self):
        for bad in (-1, 1.0, True, "1", None):
            with self.assertRaises(ValueError):
                reveal_first_k(self.rows, self.frozen, bad)

    def test_rejects_unknown_session(self):
        with self.assertRaises(ValueError):
            reveal_first_k(self.rows, {"S999"}, 1)

    def test_rejects_gaps_or_repeats_in_turns(self):
        gap = [r for r in self.rows if r.case_id != "S000-0"]
        rep = self.rows + [replace(self.rows[0], case_id="S000-x")]
        for bad in (gap, rep):
            with self.assertRaises(ValueError):
                reveal_first_k(bad, self.frozen, 1)

    def test_rejects_rows_that_are_not_turns(self):
        with self.assertRaises(ValueError):
            reveal_first_k([("a", "s1")], set(), 1)


class Checker(unittest.TestCase):
    """The checker must catch each kind of leak it claims to catch."""

    def setUp(self):
        self.parts = reveal_first_k(make_turns(), load_frozen(), 1)

    def test_catches_label_in_revealed(self):
        train, revealed, targets = self.parts
        # Swap one revealed turn for its labelled Turn: same turn, plus intent.
        full = {r.case_id: r for r in make_turns()}
        leaked = [full[revealed[0].case_id]] + revealed[1:]
        self.assertEqual(check_reveal(train, leaked, targets, 1),
                         ["a revealed turn exposes its intent label"])

    def test_catches_test_session_in_train(self):
        train, revealed, targets = self.parts
        self.assertTrue(check_reveal(train + targets[:1], revealed, targets, 1))

    def test_catches_future_turn_revealed(self):
        train, revealed, targets = self.parts
        t = targets[0]
        future = RevealedTurn(t.case_id, t.session_id, t.turn, t.query)
        self.assertTrue(check_reveal(train, revealed + [future], targets, 1))


class Predictors(unittest.TestCase):
    def test_one_prediction_per_target_and_no_target_text_used(self):
        train, revealed, targets = reveal_first_k(make_turns(), load_frozen(), 1)
        # Blank the targets' text and labels: predictions must not change.
        blind = [Turn(t.case_id, t.session_id, t.user_id, t.turn, "", "")
                 for t in targets]
        for name, fn in PREDICTORS:
            preds = fn(train, revealed, targets)
            self.assertEqual(len(preds), len(targets), name)
            self.assertEqual(preds, fn(train, revealed, blind), name)


if __name__ == "__main__":
    unittest.main()
