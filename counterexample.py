"""First attempt: does an unsuitable recommendation pass, and why?

What a passing evaluation (evaluate(model) == []) claims
    For each of the three fixture briefs, asked once and in order, the model
    returned (without timing out) an exact opportunity ID that is in that
    case's human-written acceptable set.  Nothing more: not live-model
    quality, not correct audience labels, not robustness to reworded briefs,
    not the performer's decision.  And it is only as strong as the
    evaluator: if the evaluator checks the wrong thing, [] means less.

Two ways an unsuitable recommendation could still pass
    H1 (evaluator logic)  The evaluator checks "is this a real opportunity?"
                          (any known ID) rather than "does it fit this
                          brief?"  Every known ID passes every case.
    H2 (fixture spec)     The evaluator reads the case's set, but a human
                          wrote one set too wide, e.g. `seniors` copied from
                          `either` as {"workshop", "concert"}.

Counterexample that tells them apart (predicted BEFORE running)
    Two mirrored models: always "workshop", then always "concert".
    Run each with the real fixture, then with `seniors` widened as in H2.

                              always-workshop   always-concert
        H1  (fixture ignored)   []                []          (both fixtures)
        H2  (widened seniors)   []                ['youth']
        correct evaluator       ['seniors']       ['youth']

    Prediction for the starter: H1.  Its result will not change when the
    fixture changes, because it never reads `allowed`.

Run:  python3 counterexample.py
"""

import evaluation

WIDENED = [
    (cid, brief, frozenset({"workshop", "concert"}) if cid == "seniors" else ok)
    for cid, brief, ok in evaluation.CASES
]


def mirrored(cases):
    saved = evaluation.CASES
    evaluation.CASES = cases
    try:
        return (evaluation.evaluate(lambda brief: "workshop"),
                evaluation.evaluate(lambda brief: "concert"))
    finally:
        evaluation.CASES = saved


real = mirrored(evaluation.CASES)
widened = mirrored(WIDENED)

print(f"{'fixture':<18}{'always-workshop':<18}always-concert")
print(f"{'real':<18}{str(real[0]):<18}{real[1]}")
print(f"{'widened seniors':<18}{str(widened[0]):<18}{widened[1]}")

if real == widened == ([], []):
    print("Verdict: H1. The evaluator ignores the acceptable sets.")
elif real == (["seniors"], ["youth"]) and widened == ([], ["youth"]):
    print("Verdict: the evaluator reads each case's set; "
          "an H2 fixture error would show up as ([], ['youth']).")
else:
    print("Verdict: matches neither prediction. Investigate.")
