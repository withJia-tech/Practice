import math
from copy import deepcopy
from weights import weights
def close(actual, expected):
    assert len(actual) == len(expected)
    for row, wanted in zip(actual, expected):
        assert len(row) == len(wanted)
        assert all(math.isclose(a, b, abs_tol=1e-12)
                   for a, b in zip(row, wanted))
CASES = [
    ([[0, 0], [0, 0]], [[.5, .5], [.5, .5]]),
    ([[math.log(3), 0], [0, 0]], [[.75, .25], [.5, .5]]),
    ([[math.log(3), 0, 0]], [[.6, .2, .2]]),
    ([[0], [7]], [[1], [1]]),
    ([[1000, 1000]], [[.5, .5]]),
    ([[-1000, -1000]], [[.5, .5]]),
    ([[0, math.log(9)]], [[.1, .9]]),
]
BAD = [
    [], [[]], [[1], [1, 2]], [[True]],
    [[float("nan")]], [[float("inf")]], [[1001]], None,
]
def verify(fn):
    for scores, expected in CASES:
        before = deepcopy(scores)
        close(fn(scores), expected)
        assert scores == before
    base = [[math.log(3), 0], [0, 0]]
    close(fn(base[:1]), fn(base)[:1])
    close(fn(base + [[9, -9]])[:2], fn(base))
    close(fn(base[::-1]), fn(base)[::-1])
    close(fn([r[::-1] for r in base]),
          [r[::-1] for r in fn(base)])
    close(fn([[x + 10 for x in base[0]], base[1]]), fn(base))
    for bad in BAD:
        try:
            fn(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(("accepted invalid", bad))
verify(weights)
print("PASS")
