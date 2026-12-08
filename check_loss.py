import math
from loss import pair_loss
def check(pair_loss):
    cases = [
        (0, 1, math.log(2)), (0, -1, math.log(2)),
        (1000, -1, 1000.0), (-1000, 1, 1000.0),
        (1000, 1, 0.0), (-1000, -1, 0.0),
        (math.log(3), 1, math.log(4 / 3)),
        (math.log(3), -1, math.log(4)),
        # Stretch, derived by hand: exp(-y*s) = 1/7 -> log(8/7); = 9 -> log(10).
        (math.log(7), 1, math.log(8 / 7)),
        (-math.log(9), 1, math.log(10)),
    ]
    for score, label, expected in cases:
        actual = pair_loss(score, label)
        assert math.isfinite(actual) and actual >= 0
        assert math.isclose(
            actual, expected, rel_tol=1e-12, abs_tol=1e-12
        )
    tiny = pair_loss(40, 1)
    assert tiny > 0 and math.isclose(
        tiny, math.exp(-40), rel_tol=1e-12
    )
    for score in (-1000, -5, 0, 5, 1000):
        assert pair_loss(score, 1) == pair_loss(-score, -1)
    assert pair_loss(-5, 1) > pair_loss(0, 1) > pair_loss(5, 1)
    for score, label in [
        (True, 1), (float("nan"), 1), (float("inf"), 1),
        (1001, 1), ("2", 1), (2, True), (2, 0), (2, 1.0),
    ]:
        try:
            pair_loss(score, label)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid input accepted")
    print("All public checks passed")
if __name__ == "__main__":
    check(pair_loss)
