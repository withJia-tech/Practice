"""Regression checks: invalid inputs must never reach scoring."""

import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import leakage_demo as demo


class FrozenMembership(unittest.TestCase):
    def test_checked_in_membership_is_used_exactly(self):
        cases = demo.make_cases()
        sessions = demo.load_test_sessions()
        train, test = demo.split_frozen_cases(cases, sessions)
        self.assertEqual({c.session_id for c in test}, sessions)
        self.assertFalse({c.session_id for c in train} & sessions)
        self.assertEqual((len(train), len(test), len(sessions)), (166, 43, 12))

    def test_file_controls_membership_without_seed_fallback(self):
        # A temporary fixture tests the loader; it does not edit the real file.
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sessions.txt"
            path.write_text("S000\nS001\n", encoding="utf-8")
            with patch.object(demo, "FROZEN_TEST_SESSIONS", path), \
                    patch.object(demo, "split_cases", side_effect=AssertionError("seed fallback")):
                sessions = demo.load_test_sessions()
                train, test = demo.split_frozen_cases(demo.make_cases(), sessions)
            self.assertEqual({c.session_id for c in test}, {"S000", "S001"})
            self.assertFalse({c.session_id for c in train} & sessions)

    def test_empty_blank_and_duplicate_entries_rejected(self):
        for content in ["", "\n", "S005\n\nS007\n", "S005\nS005\n", "S005\n S005 \n"]:
            with self.subTest(content=content), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "sessions.txt"
                path.write_text(content, encoding="utf-8")
                with self.assertRaises(demo.EvaluationError):
                    demo.load_test_sessions(path)

    def test_missing_file_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(FileNotFoundError):
                demo.load_test_sessions(Path(directory) / "missing.txt")

    def test_unknown_session_rejected(self):
        with self.assertRaisesRegex(ValueError, "unknown test sessions"):
            demo.split_frozen_cases(demo.make_cases(), frozenset({"S999"}))


class ScoringGate(unittest.TestCase):
    def setUp(self):
        self.cases = demo.make_cases()
        self.sessions = demo.load_test_sessions()
        self.train, self.test = demo.split_frozen_cases(self.cases, self.sessions)

    def assertBlocked(self, train, test, cases=None, sessions=None):
        with patch.object(demo, "_score_accuracy") as scorer:
            with self.assertRaises(ValueError):
                demo.nn_accuracy(self.cases if cases is None else cases, train, test,
                                 test_sessions=self.sessions if sessions is None else sessions)
            scorer.assert_not_called()

    def test_valid_frozen_split_retains_original_score(self):
        self.assertAlmostEqual(demo.nn_accuracy(self.cases, self.train, self.test,
                                               test_sessions=self.sessions), 18 / 43)

    def test_leaky_row_split_never_calls_scorer(self):
        self.assertBlocked(*demo.split_cases_faulty(self.cases))

    def test_dropped_duplicated_and_invented_cases_never_score(self):
        for test in [self.test[1:], self.test + self.test[:1],
                     self.test + [replace(self.test[0], case_id="invented")]]:
            with self.subTest(test_size=len(test)):
                self.assertBlocked(self.train, test)

    def test_changed_query_or_answer_cannot_pass_by_reusing_an_id(self):
        for changed in [replace(self.test[0], query="changed query"),
                        replace(self.test[0], intent="changed intent")]:
            with self.subTest(changed=changed):
                self.assertBlocked(self.train, [changed] + self.test[1:])

    def test_other_valid_session_partition_is_not_the_frozen_partition(self):
        train, test = demo.split_frozen_cases(self.cases, frozenset({"S000"}))
        self.assertEqual(demo.check_contract(self.cases, train, test), [])
        self.assertBlocked(train, test)

    def test_empty_partitions_never_score(self):
        self.assertBlocked(self.cases, [], sessions=frozenset())
        self.assertBlocked([], self.cases,
                           sessions=frozenset(c.session_id for c in self.cases))

    def test_duplicate_source_ids_never_score(self):
        self.assertBlocked(self.train, self.test, cases=self.cases + self.cases[:1])

    def test_report_cannot_print_an_accuracy_after_failure(self):
        output = io.StringIO()
        with patch.object(demo, "_score_accuracy") as scorer, contextlib.redirect_stdout(output):
            with self.assertRaises(demo.EvaluationError):
                demo.report("leaky", self.cases, *demo.split_cases_faulty(self.cases),
                            test_sessions=self.sessions)
            scorer.assert_not_called()
        self.assertEqual(output.getvalue(), "")


class Runner(unittest.TestCase):
    def run_with_file(self, content):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sessions.txt"
            if content is not None:
                path.write_bytes(content)
            output, errors = io.StringIO(), io.StringIO()
            with patch.object(demo, "FROZEN_TEST_SESSIONS", path), \
                    patch.object(demo, "_score_accuracy") as scorer, \
                    contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
                status = demo.main()
                scorer.assert_not_called()
        self.assertEqual(status, 1)
        self.assertEqual(output.getvalue(), "")
        self.assertIn("BLOCKED:", errors.getvalue())
        self.assertIn("No score produced", errors.getvalue())

    def test_missing_malformed_and_unknown_file_stop_runner(self):
        for content in [None, b"", b"S005\n\n", b"S005\nS005\n", b"S999\n", b"\xff"]:
            with self.subTest(content=content):
                self.run_with_file(content)

    def test_failed_contract_stops_runner(self):
        output, errors = io.StringIO(), io.StringIO()
        with patch.object(demo, "check_contract", return_value=["C1: injected overlap"]), \
                patch.object(demo, "_score_accuracy") as scorer, \
                contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            self.assertEqual(demo.main(), 1)
            scorer.assert_not_called()
        self.assertEqual(output.getvalue(), "")
        self.assertIn("C1: injected overlap", errors.getvalue())

    def test_runner_does_not_generate_membership(self):
        output = io.StringIO()
        with patch.object(demo, "split_cases", side_effect=AssertionError("seed fallback")), \
                contextlib.redirect_stdout(output):
            self.assertEqual(demo.main(), 0)
        self.assertIn("1-NN acc=0.42", output.getvalue())
        self.assertIn(demo.CLAIM, output.getvalue())

    def test_command_works_from_another_directory(self):
        script = Path(demo.__file__).resolve()
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run([sys.executable, str(script)], cwd=directory,
                                    capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("frozen sessions", result.stdout)
        self.assertIn("1-NN acc=0.42", result.stdout)
        self.assertEqual(result.stderr, "")

    def test_command_exits_nonzero_when_membership_is_missing(self):
        # Isolated copy: do not remove or edit the real frozen file.
        source = Path(demo.__file__).resolve().parent
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            for name in ["leakage_demo.py", "split_cases.py"]:
                (target / name).write_bytes((source / name).read_bytes())
            result = subprocess.run([sys.executable, str(target / "leakage_demo.py")],
                                    capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("BLOCKED:", result.stderr)
        self.assertIn("No score produced", result.stderr)


if __name__ == "__main__":
    unittest.main()
