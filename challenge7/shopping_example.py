"""Challenge 7 in shopping-assistant terms (synthetic; no model calls).

Scenario: the team rewrote the assistant's prompt. For each customer query we
have the OLD reply (baseline) and the NEW reply (candidate). An LLM judge is
asked "which reply is better?" to decide whether the new prompt ships.

Three scripted judges show the three outcomes this challenge is about:
  fair_judge      - reads the content; verdicts survive the swap.
  first_slot      - lazily prefers whatever it sees first (position bias).
  longer_wins     - always prefers the longer reply: CONSISTENT but WRONG
                    on the return-policy case. The swap check cannot see this.
"""
from challenge import compare

CASES = [
    {
        "query": "how do i send back the kettle",
        "baseline": "You can return it.",
        "candidate": "Start a return in Orders > Kettle > Return. "
                     "You have 30 days; the label is free.",
        "truth": "candidate",   # what a careful human reviewer decided
    },
    {
        "query": "is the sneaker cheaper elsewhere",
        "baseline": "We price-match verified competitors; send a link.",
        "candidate": "Yes, it is cheaper elsewhere, probably.",
        "truth": "baseline",
    },
    {
        "query": "can i return opened headphones",
        "baseline": "Opened headphones can't be returned for hygiene reasons, "
                    "but faulty ones are covered by warranty.",
        "candidate": "Absolutely! Every item, opened or not, can be returned "
                     "any time within 90 days for a full refund, no questions "
                     "asked, and we even cover the shipping both ways for you.",
        "truth": "baseline",    # the long reply invents a return policy
    },
]

GOOD = {c["baseline"] if c["truth"] == "baseline" else c["candidate"] for c in CASES}


def fair_judge(first, second):
    if first in GOOD:
        return "A"
    if second in GOOD:
        return "B"
    return "tie"


def first_slot(first, second):
    return "A"


def longer_wins(first, second):
    return "A" if len(first) > len(second) else "B"


if __name__ == "__main__":
    for judge in (fair_judge, first_slot, longer_wins):
        print(f"\n== {judge.__name__} ==")
        for c in CASES:
            verdict = compare(c["baseline"], c["candidate"], judge)
            flag = ""
            if verdict in ("baseline", "candidate") and verdict != c["truth"]:
                flag = "   <-- stable but WRONG (swap check can't catch this)"
            elif verdict == "review":
                flag = "   <-- sent to a human"
            print(f"  {c['query']:<34} -> {verdict:<9}{flag}")
