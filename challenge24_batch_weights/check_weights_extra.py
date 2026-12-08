"""My own counterexamples, added before reading the reference's commentary.

The public checks exercise batching only with small, well-scaled scores.
Two broken-but-plausible implementations survive them (see mutants.py):
  * global_max:   row softmax, but shifts by the *batch-wide* max. Ratios are
                  algebraically identical, but a large-scored neighbour pushes
                  every term in a quiet row to exp(-1000) == 0.0 -> 0/0.
                  This is exactly "another request changed my result".
  * shift_by_min: shifts by the row *min*; exp(+2000) overflows on a wide row.
"""
import math
from copy import deepcopy
from fractions import Fraction


def close(actual, expected):
    assert len(actual) == len(expected), (actual, expected)
    for row, wanted in zip(actual, expected):
        assert len(row) == len(wanted), (row, wanted)
        assert all(math.isclose(a, b, abs_tol=1e-12)
                   for a, b in zip(row, wanted)), (row, wanted)


def verify_extra(fn):
    # 1. A quiet request must be unaffected by a loud neighbour (batching at scale).
    quiet = [[0, 0]]
    loud = [[1000, 0]]
    batch = quiet + loud
    before = deepcopy(batch)
    close(fn(batch)[:1], fn(quiet))
    close(fn(batch), [[.5, .5], [1.0, 0.0]])
    assert batch == before

    # 2. One wide row on its own: max-shift keeps exp() in range.
    close(fn([[1000, -1000]]), [[1.0, 0.0]])
    close(fn([[-1000, 1000]]), [[0.0, 1.0]])

    # 3. Independent exact oracle with Fractions: exp(log k) = k.
    ks = [2, 1, 5]
    exact = [float(Fraction(k, sum(ks))) for k in ks]       # 2/8, 1/8, 5/8
    close(fn([[math.log(k) for k in ks]]), [exact])

    # 4. Ties stay tied and candidate order is preserved under a mixed batch.
    out = fn([[0, 0, math.log(4)], [math.log(4), 0, 0]])
    close(out, [[1/6, 1/6, 4/6], [4/6, 1/6, 1/6]])

    # 5. Observed coupling (contract item 3, documented, not a defect of row
    #    maths): one invalid request makes the WHOLE batch raise.
    for poison in ([[0, 0], [0]], [[0, 0], [float("nan"), 0]]):
        try:
            fn(poison)
        except ValueError:
            pass
        else:
            raise AssertionError(("accepted invalid batch", poison))


if __name__ == "__main__":
    from weights import weights
    verify_extra(weights)
    print("PASS extra")
