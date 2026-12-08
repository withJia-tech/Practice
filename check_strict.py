"""Extra checks for contract points the public checks do not reach.

The public scripted model ignores the brief, and none of its expected
results lists more than one failure.  So these points go untested:
  * each case gets its own brief, once, in fixture order, wherever a
    timeout falls (the public checks only put one in the middle);
  * failures come back in fixture order;
  * near-miss IDs (" concert", "Concert") count as unknown and fail
    instead of being quietly normalised;
  * standard-library timeouts are counted, not just the built-in one.  On
    Python 3.10, asyncio.TimeoutError and concurrent.futures.TimeoutError
    are different classes; from 3.11 they are aliases, so check 4 only
    tests anything on 3.10.

The expected values below come from the audience table and the contract,
not from evaluation.CASES, so a mistake in the fixture cannot change them.

Run:  python3 check_strict.py
"""

from evaluation import evaluate

BRIEFS = [
    "Prioritise reaching young performers.",
    "Prioritise reaching senior residents.",
    "Either audience fits equally well.",
]

# 1. Each brief is asked once, in order, wherever a timeout falls.
#    Answers are always "workshop", which is wrong only for seniors.
for timeout_at, expected in [(None, ["seniors"]),
                             (0, ["youth", "seniors"]),
                             (1, ["seniors"]),
                             (2, ["seniors", "either"])]:
    asked = []
    def model(brief):
        asked.append(brief)
        if len(asked) - 1 == timeout_at:
            raise TimeoutError
        return "workshop"
    actual = evaluate(model)
    assert asked == BRIEFS, ("briefs asked", timeout_at, asked)
    assert actual == expected, ("timeout at", timeout_at, actual, expected)

# 2. A model that reads the brief must pass with either valid tie answer.
#    The same model with the audiences swapped must fail both priority cases,
#    in fixture order.
def reads_brief(answers):
    return lambda brief: answers[brief]

for tie in ("workshop", "concert"):
    right = dict(zip(BRIEFS, ["workshop", "concert", tie]))
    assert evaluate(reads_brief(right)) == [], ("right answers", tie)
wrong = dict(zip(BRIEFS, ["concert", "workshop", "workshop"]))
assert evaluate(reads_brief(wrong)) == ["youth", "seniors"], "swapped audiences"

# 3. Near-miss IDs and other non-strings are failures, not repairs.
for bad in (" concert", "Concert", "concert\n", None, b"concert", ["concert"]):
    answers = dict(zip(BRIEFS, ["workshop", bad, "concert"]))
    assert evaluate(reads_brief(answers)) == ["seniors"], ("near miss", bad)

# 4. A library timeout at seniors is a failed case, and evaluation continues.
import asyncio
import concurrent.futures

for exc in (asyncio.TimeoutError, concurrent.futures.TimeoutError):
    asked = []
    def model(brief):
        asked.append(brief)
        if brief == BRIEFS[1]:
            raise exc()
        return "workshop"
    assert evaluate(model) == ["seniors"], ("library timeout", exc)
    assert asked == BRIEFS, ("library timeout", exc, asked)

print("Strict checks passed")
