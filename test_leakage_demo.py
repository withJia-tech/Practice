import unittest

from leakage_demo import (check_contract, leaked_groups, make_cases,
                         split_cases, split_cases_faulty)


class DataContract(unittest.TestCase):
    def setUp(self):
        self.cases = make_cases()

    def test_faulty_split_violates_c1(self):
        train, test = split_cases_faulty(self.cases)
        self.assertTrue(leaked_groups(train, test),
                        "row split should leak sessions; the checker is blind")

    def test_session_split_honours_contract(self):
        for seed in range(20):
            train, test = split_cases(self.cases, seed=seed, group_key="session_id")
            self.assertEqual(check_contract(self.cases, train, test), [],
                             f"seed={seed}")

    def test_deterministic(self):  # C3
        self.assertEqual(split_cases(self.cases, seed=7, group_key="session_id"),
                         split_cases(self.cases, seed=7, group_key="session_id"))

    def test_checker_catches_duplicates(self):
        train, test = split_cases(self.cases, group_key="session_id")
        self.assertTrue(check_contract(self.cases, train, test + train[:1]))

    def test_user_level_dependence_is_not_covered(self):
        # Documents the limitation: C1 passes yet users still cross.
        train, test = split_cases(self.cases, group_key="session_id")
        self.assertFalse(leaked_groups(train, test, "session_id"))
        self.assertTrue(leaked_groups(train, test, "user_id"))
        # Stricter grouping removes that known dependence too.
        train, test = split_cases(self.cases, group_key="user_id")
        self.assertFalse(leaked_groups(train, test, "user_id"))


if __name__ == "__main__":
    unittest.main()
