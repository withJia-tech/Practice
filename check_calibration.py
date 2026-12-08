from math import isclose
from calibration import ece, report
CASES = [
    ([(0.1, True), (0.9, False)], 0.9),
    ([(0.1, False), (0.9, True)], 0.1),
    ([(0, False), (1, True)], 0),
    ([(1, False)], 1),
    ([(0, True)], 1),
    ([(0.5, True), (0.9, False)], 0.2),
    ([(0.1, False), (0.1, False), (0.9, False)], 11 / 30),
    ([(0.6, True), (0.8, False)], 0.2),
]
INVALID = [
    [], None, [(0.2,)], [(float("nan"), True)],
    [(float("inf"), True)], [(-0.1, True)], [(1.1, True)],
    [(True, True)], [(0.2, 1)],
]
for rows, expected in CASES:
    assert isclose(ece(rows), expected, abs_tol=1e-12), rows
    assert isclose(ece(rows[::-1]), expected, abs_tol=1e-12)
for rows in INVALID:
    try:
        ece(rows)
    except ValueError:
        pass
    else:
        raise AssertionError(("accepted invalid", rows))
assert report(CASES[0][0], enabled=False) == {
    "status": "unavailable", "ece": None
}
assert isclose(report(CASES[0][0])["ece"], 0.9)
print("PASS: 8 cases, reversed orders, 9 invalid cases, recovery")
