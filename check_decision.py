from decision import assess
def check(assess):
    cases = [
        ([2, 1], [1, 5], (1, 5, 4)),
        ([100, 101], [1, 5], (0, 1, 0)),
        ([2, 2], [8, 1], (0, 8, 7)),
        ([3, 1], [4, 4], (1, 4, 0)),
        ([9], [0], (0, 0, 0)),
        ([9, 2, 6], [3, 7, 1], (1, 7, 6)),
    ]
    for predicted, actual, expected in cases:
        before = (predicted[:], actual[:])
        assert assess(predicted, actual) == expected
        assert (predicted, actual) == before
        shifted = [p + 10 for p in predicted]
        assert assess(shifted, actual) == expected
    assert assess([2, 1], [101, 105]) == (1, 105, 4)
    for p, a in [
        ([], []), ([1], []), (None, [1]), ([True], [1]),
        ([1], [1.0]), ([1], [-1]), ([1001], [1]),
    ]:
        try:
            assess(p, a)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid input accepted")
    print("All public checks passed")
check(assess)
