"""Challenge 7: swapped-order LLM-judge reconciliation (Zheng et al., 2023, §3.3-3.4).

The model proposes; this code decides. A winner is declared only when the same
*answer* (not the same *position*) wins in both orders. An agreed tie is "tie";
any other disagreement is "review" for a human. Nothing here authorises publishing.
"""

VALID_VOTES = ("A", "B", "tie")

# Each call's positions mean different answers, so each gets its own mapping
# from a position label to a stable answer identity.
FORWARD = {"A": "baseline", "B": "candidate", "tie": "tie"}  # judge(baseline, candidate)
REVERSE = {"A": "candidate", "B": "baseline", "tie": "tie"}  # judge(candidate, baseline)


def _is_answer(value):
    return type(value) is str and value.strip() != ""


def _vote(judge, first, second):
    result = judge(first, second)  # callback exceptions propagate unchanged
    # type() check: rejects str subclasses and keeps True/1/None out of dict lookups
    if type(result) is not str or result not in VALID_VOTES:
        raise ValueError(f"Judge must return one of {VALID_VOTES}, got {result!r}")
    return result


def compare(baseline, candidate, judge):
    if not (_is_answer(baseline) and _is_answer(candidate)):
        raise ValueError("Both answers must be nonblank strings")
    if baseline == candidate:
        raise ValueError("Answers must be distinct")

    forward = FORWARD[_vote(judge, baseline, candidate)]
    reverse = REVERSE[_vote(judge, candidate, baseline)]

    return forward if forward == reverse else "review"


if __name__ == "__main__":
    print(compare("Original response", "Revised response", lambda first, second: "A"))
