from fractions import Fraction
from math import comb


def pass_at_k(n, c, k):
    """Exact chance that k distinct attempts, chosen uniformly without
    replacement from n recorded attempts (c of which passed), include at least
    one pass. Chen et al. (2021) Eq. 1, as an exact Fraction."""
    if (any(type(x) is not int for x in (n, c, k))
        or not 1 <= n <= 1000
        or not 0 <= c <= n
        or not 1 <= k <= n):
        raise ValueError("invalid counts")
    # all selections minus the ones made only of failures; comb(m, k) is 0 when k > m
    return 1 - Fraction(comb(n - c, k), comb(n, k))
