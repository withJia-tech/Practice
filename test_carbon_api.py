"""Tests beyond check.py for estimate().

check.py's only absolute oracle (1000 W, 3600 s, PUE 1) sets three of the
four inputs to a multiplicative identity, and no valid case changes
power_w. A handler that ignored power_w would pass every public check.
The oracle below has no identity inputs.
"""

import copy
import math
import unittest

from carbon_api import estimate

BAD = (400, {"error": "invalid_input"})
BASE = dict(power_w=1000, duration_s=3600, pue=1, intensity_g_kwh=400)


class AbsoluteMagnitude(unittest.TestCase):
    def test_oracle_with_no_identity_inputs(self):
        # Worked by hand: 250 W = 0.25 kW; 7200 s = 2 h; 0.25 * 2 = 0.5 kWh;
        # * PUE 1.2 = 0.6 kWh; * 500 g/kWh = 300 g.
        status, out = estimate(dict(power_w=250, duration_s=7200,
                                    pue=1.2, intensity_g_kwh=500))
        self.assertEqual(status, 200)
        self.assertTrue(math.isclose(out["energy_kwh"], 0.6, rel_tol=1e-12))
        self.assertTrue(math.isclose(out["carbon_g"], 300, rel_tol=1e-12))

    def test_one_watt_second_is_one_joule(self):
        # 1 W for 1 s = 1 J = 1 / 3.6e6 kWh. A second anchor, at another scale.
        _, out = estimate(BASE | {"power_w": 1, "duration_s": 1})
        self.assertTrue(math.isclose(out["energy_kwh"], 1 / 3.6e6, rel_tol=1e-12))


class RelativeProperties(unittest.TestCase):
    """These pass even with a constant unit error. Run them alongside the
    absolute tests, never in place of them."""

    def test_carbon_over_energy_is_intensity(self):
        # Guards the carbon step only; says nothing about energy's scale.
        _, out = estimate(dict(power_w=310, duration_s=95,
                               pue=1.37, intensity_g_kwh=233))
        self.assertTrue(math.isclose(out["carbon_g"] / out["energy_kwh"], 233,
                                     rel_tol=1e-12))

    def test_split_run_sums_to_whole(self):
        whole = estimate(BASE)[1]
        a = estimate(BASE | {"duration_s": 1000})[1]
        b = estimate(BASE | {"duration_s": 2600})[1]
        for key in ("energy_kwh", "carbon_g"):
            self.assertTrue(math.isclose(a[key] + b[key], whole[key], rel_tol=1e-12))


class ZerosAndRequest(unittest.TestCase):
    def test_zero_intensity_keeps_positive_energy(self):
        self.assertEqual(estimate(BASE | {"intensity_g_kwh": 0}),
                         (200, {"energy_kwh": 1.0, "carbon_g": 0.0}))

    def test_zero_power_is_valid(self):
        self.assertEqual(estimate(BASE | {"power_w": 0}),
                         (200, {"energy_kwh": 0.0, "carbon_g": 0.0}))

    def test_request_unchanged(self):
        body = dict(power_w=250, duration_s=7200, pue=1.2, intensity_g_kwh=500)
        before = copy.deepcopy(body)
        estimate(body)
        self.assertEqual(body, before)


class Rejections(unittest.TestCase):
    def test_bool_in_any_field(self):
        for key in BASE:
            with self.subTest(key=key):
                self.assertEqual(estimate(BASE | {key: True}), BAD)

    def test_int_too_large_for_float(self):
        self.assertEqual(estimate(BASE | {"power_w": 10**400}), BAD)

    def test_energy_overflows(self):
        self.assertEqual(estimate(BASE | {"power_w": 1e308, "duration_s": 1e308}), BAD)

    def test_only_carbon_overflows(self):
        # Energy is finite (~1e303 kWh); carbon overflows to inf.
        self.assertEqual(estimate(BASE | {"power_w": 1e306,
                                          "intensity_g_kwh": 1e10}), BAD)

    def test_shape_negatives_and_low_pue(self):
        # Repeats check.py's coverage so `python3 -m unittest` alone holds it.
        cases = [None, list(BASE), BASE | {"extra": 1}, BASE | {"pue": 0.9}]
        cases += [BASE | {key: -1} for key in BASE]
        for body in cases:
            with self.subTest(body=body):
                self.assertEqual(estimate(body), BAD)

    def test_missing_field(self):
        body = dict(BASE)
        del body["pue"]
        self.assertEqual(estimate(body), BAD)


if __name__ == "__main__":
    unittest.main()
