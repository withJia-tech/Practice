from fractions import Fraction
from report import worst
cases = [
    ([("keyboard", 90, 100), ("touch", 1, 2)], Fraction(1, 2)),
    ([("touch", 0, 1), ("keyboard", 90, 100), ("touch", 1, 1)], Fraction(1, 2)),
    ([("keyboard", 0, 2), ("touch", 1, 1)], 0),
    ([("keyboard", 1, 1), ("touch", 0, 0)], None),
    ([], None),
    ([("touch", 3, 4), ("keyboard", 6, 8)], Fraction(3, 4)),
]
for rows, expected in cases:
    actual = worst(rows)
    assert actual == expected, (rows, actual, expected)
    assert actual is None or isinstance(actual, Fraction)
for bad in [("touch", 2, 1), ("mouse", 1, 1), ("touch", True, 1)]:
    try:
        worst([bad])
    except ValueError:
        continue
    raise AssertionError(f"Accepted invalid batch: {bad}")
print("Public checks passed")
