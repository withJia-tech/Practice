"""Stretch: a second alias for an UNSUPPORTED claim must not be counted twice.

The frozen rubric in evaluate.py is left untouched. This check swaps in a
hypothetical rubric v2 (adds "booked" -> "scheduled") for the duration of the
test only, because a new equivalence is a versioned rubric change, not a
silent edit to the evaluator.
"""
import evaluate

RUBRIC_V2_ALIASES = {**evaluate.ALIASES, "booked": "scheduled"}


def check_stretch():
    frozen = evaluate.ALIASES
    evaluate.ALIASES = RUBRIC_V2_ALIASES
    try:
        cases = [
            # Two surface forms of one unsupported claim: one denominator unit.
            (["scheduled", "booked", "priority_fit"], (1, 2, 0.5)),
            # Repetition of both forms still one unit.
            (["booked"] * 3 + ["scheduled"] * 2 + ["low_energy"], (1, 2, 0.5)),
            # Unsupported alias alone: present, counted once, never supported.
            (["booked", "booked"], (0, 1, 0.0)),
            # Supported and unsupported aliases together.
            (["supports_goal", "booked", "priority_fit", "scheduled"], (1, 2, 0.5)),
        ]
        for claims, expected in cases:
            before = claims[:]
            got = evaluate.score(claims)
            assert got == expected, (claims, got, expected)
            assert evaluate.score(list(reversed(claims))) == expected
            assert claims == before
    finally:
        evaluate.ALIASES = frozen
    # The frozen rubric does NOT know "booked": it is an unknown, separate,
    # unsupported claim there. This makes the rubric dependency visible.
    assert evaluate.score(["scheduled", "booked", "priority_fit"]) == (1, 3, 1 / 3)
    print("stretch: 4 rubric-v2 cases + 1 frozen-rubric contrast passed")


check_stretch()
