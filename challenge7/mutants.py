"""Rubric evidence: does the nine-case table catch two plausible bugs?

1. No reverse mapping: the second vote is read with the forward table, i.e.
   "position A won" is treated as "baseline won" both times.
2. Disagreement-as-tie: any non-matching pair is returned as "tie".
"""
from challenge import FORWARD, _vote

EXPECTED = {
    ("A", "A"): "review", ("A", "B"): "baseline", ("A", "tie"): "review",
    ("B", "A"): "candidate", ("B", "B"): "review", ("B", "tie"): "review",
    ("tie", "A"): "review", ("tie", "B"): "review", ("tie", "tie"): "tie",
}


def no_reverse_mapping(b, c, judge):
    f, r = FORWARD[_vote(judge, b, c)], FORWARD[_vote(judge, c, b)]
    return f if f == r else "review"


def disagreement_as_tie(b, c, judge):
    from challenge import REVERSE
    f, r = FORWARD[_vote(judge, b, c)], REVERSE[_vote(judge, c, b)]
    return f if f == r else "tie"


for mutant in (no_reverse_mapping, disagreement_as_tie):
    failing = []
    for votes, expected in EXPECTED.items():
        it = iter(votes)
        got = mutant("old", "new", lambda a, b: next(it))
        if got != expected:
            failing.append(f"{votes}->{got!r} (want {expected!r})")
    print(f"{mutant.__name__}: caught in {len(failing)}/9 cases")
    for line in failing:
        print("   ", line)
