from fractions import Fraction
def pass_at_k(n, c, k):
    if (any(type(x) is not int for x in (n, c, k))
        or not 1 <= n <= 1000
        or not 0 <= c <= n
        or not 1 <= k <= n):
        raise ValueError("invalid counts")
    return 1 - Fraction(n - c, n) ** k
