"""Transfer tests for carbon_api.estimate, beyond the public check.py cases.

Each absolute-magnitude oracle below is worked out by hand from the unit
definitions, not by running estimate(), so a wrong constant factor cannot
pass by agreeing with itself.
"""

import copy
import unittest

from carbon_api import estimate

BASE = dict(power_w=1000, duration_s=3600, pue=1, intensity_g_kwh=400)
BAD = (400, {"error": "invalid_input"})


class AbsoluteMagnitude(unittest.TestCase):
    # A second oracle, independent of the public 1 kW x 1 h case:
    # 250 W for 4 h = 1 kWh at the meter; PUE 1.2 -> 1.2 kWh; x 500 g/kWh -> 600 g.
    def test_second_reference_case(self):
        status, out = estimate(dict(power_w=250, duration_s=4 * 3600,
                                    pue=1.2, intensity_g_kwh=500))
        self.assertEqual(status, 200)
        self.assertAlmostEqual(out["energy_kwh"], 1.2, places=12)
        self.assertAlmostEqual(out["carbon_g"], 600.0, places=9)

    # 60 W for 60 s = 3600 J = 0.001 kWh. A seconds-as-hours bug gives 3.6.
    def test_small_job_in_joules(self):
        status, out = estimate(dict(power_w=60, duration_s=60,
                                    pue=1, intensity_g_kwh=1000))
        self.assertEqual(status, 200)
        self.assertAlmostEqual(out["energy_kwh"], 0.001, places=15)
        self.assertAlmostEqual(out["carbon_g"], 1.0, places=12)


class ScalingProperties(unittest.TestCase):
    # Necessary but NOT sufficient: these also pass on the seconds-as-hours bug.
    def test_split_run_sums_to_whole(self):
        _, whole = estimate(BASE)
        _, a = estimate(BASE | {"duration_s": 1200})
        _, b = estimate(BASE | {"duration_s": 2400})
        self.assertAlmostEqual(a["carbon_g"] + b["carbon_g"],
                               whole["carbon_g"], places=9)


class Boundaries(unittest.TestCase):
    def test_request_is_not_mutated(self):
        body = dict(BASE)
        before = copy.deepcopy(body)
        estimate(body)
        self.assertEqual(body, before)

    def test_finite_inputs_with_overflowing_result_are_rejected(self):
        self.assertEqual(estimate(BASE | {"power_w": 1e308,
                                          "duration_s": 1e308}), BAD)

    def test_huge_int_input_is_rejected_not_raised(self):
        self.assertEqual(estimate(BASE | {"power_w": 10 ** 400}), BAD)

    def test_int_subclass_and_non_dict_rejected(self):
        self.assertEqual(estimate(BASE | {"pue": True}), BAD)
        self.assertEqual(estimate(list(BASE.items())), BAD)


if __name__ == "__main__":
    unittest.main()
