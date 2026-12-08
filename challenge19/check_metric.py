from fractions import Fraction
from itertools import combinations
from metric import pass_at_k
def check(fn):
    assert fn(4, 1, 2) == Fraction(1, 2)
    assert fn(4, 2, 2) == Fraction(5, 6)
    checked = 0
    for n in range(1, 8):
        for c in range(n + 1):
            labels = [True] * c + [False] * (n - c)
            for k in range(1, n + 1):
                groups = list(combinations(labels, k))
                expected = Fraction(
                    sum(any(g) for g in groups), len(groups)
                )
                assert fn(n, c, k) == expected, (n, c, k)
                checked += 1
    for bad in [
        (0, 0, 1), (1001, 1, 1), (4, -1, 2), (4, 5, 2),
        (4, 1, 0), (4, 1, 5), (True, 1, 1), (4, 1.0, 2),
    ]:
        try:
            fn(*bad)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid counts accepted")
    print(checked, "enumerated cases + 2 examples + 8 invalid cases passed")
check(pass_at_k)
