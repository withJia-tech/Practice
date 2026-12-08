from evaluate import score
def check(score):
    cases = [
        (["priority_fit", "scheduled"], (1, 2, .5)),
        (["priority_fit"] * 9 + ["scheduled"], (1, 2, .5)),
        (["supports_goal", "priority_fit", "scheduled"], (1, 2, .5)),
        (["scheduled"] * 4 + ["priority_fit"], (1, 2, .5)),
        (["low_energy", "supports_goal"], (2, 2, 1.0)),
        (["supports_goal"], (1, 1, 1.0)),
        (["invented", "invented"], (0, 1, 0.0)),
        (["scheduled", "invented"], (0, 2, 0.0)),
        ([], (0, 0, None)),
    ]
    for claims, expected in cases:
        before = claims[:]
        assert score(claims) == expected, (claims, score(claims), expected)
        assert score(list(reversed(claims))) == expected
        assert claims == before
    for bad in [None, "priority_fit", [True], [""], [" low_energy"]]:
        try:
            score(bad)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid input accepted")
    print("14 cases passed, including reversal and input-preservation checks")
check(score)
