"""Challenge 4: stop related examples leaking into your test set.

Synthetic shopping-assistant cases. Several cases come from one session, and
cases from one session share a hidden intent and session-specific wording.
The claimed task is: generalise to UNSEEN sessions.

Data contract (testable):
    C1  No session_id appears in more than one split.
    C2  Every case lands in exactly one split (no drops, no duplicates).
    C3  The split is deterministic for a given seed.

Python 3.10+, standard library only.  Run:  python leakage_demo.py
"""

from __future__ import annotations

import random
from collections import Counter
from dataclasses import dataclass

INTENTS = ["return_item", "compare_price", "track_order", "size_advice"]
PRODUCTS = ["kettle", "sneaker", "headphones", "backpack", "lamp", "blender",
            "jacket", "monitor", "stroller", "tent", "watch", "drill"]
TEMPLATES = {
    "return_item": ["how do i send back the {p}", "refund for my {p}",
                    "{p} arrived broken can i return it"],
    "compare_price": ["is the {p} cheaper elsewhere", "best deal on a {p}",
                      "price match for {p}"],
    "track_order": ["where is my {p}", "{p} delivery status",
                    "has the {p} shipped yet"],
    "size_advice": ["which size {p} fits me", "{p} size chart",
                    "does the {p} run small"],
}
# Follow-up turns rarely restate intent; they lean on session context.
VAGUE = ["still about the {p}", "any update on the {p}", "and the {p}?",
         "following up on {p}", "re the {p} again"]


@dataclass(frozen=True)
class Case:
    case_id: str
    session_id: str
    user_id: str
    query: str
    intent: str


def make_cases(n_sessions: int = 60, seed: int = 0) -> list[Case]:
    """Each session: one user, one product, one intent, 2-5 cases.

    A session-specific token (order ref) is repeated in every case, the way a
    real session repeats an order number or product SKU.
    """
    rng = random.Random(seed)
    cases: list[Case] = []
    for s in range(n_sessions):
        sid = f"S{s:03d}"
        uid = f"U{s // 3:03d}"  # users have ~3 sessions each (see limitation)
        intent = rng.choice(INTENTS)
        product = rng.choice(PRODUCTS)
        ref = f"ord{rng.randrange(10**6):06d}"
        for k in range(rng.randint(2, 5)):
            pool = TEMPLATES[intent] if rng.random() < 0.3 else VAGUE
            q = rng.choice(pool).format(p=product)
            cases.append(Case(f"{sid}-{k}", sid, uid, f"{q} {ref}", intent))
    return cases


# --------------------------------------------------------------------------
# Deliberately faulty: splits ROWS, so sibling cases straddle train/test.
# --------------------------------------------------------------------------
def split_cases_faulty(cases: list[Case], test_frac: float = 0.2,
                       seed: int = 0) -> tuple[list[Case], list[Case]]:
    rows = list(cases)
    random.Random(seed).shuffle(rows)
    cut = int(len(rows) * (1 - test_frac))
    return rows[:cut], rows[cut:]


# --------------------------------------------------------------------------
# Fixed: split SESSIONS, then expand to cases.
# --------------------------------------------------------------------------
def split_cases(cases: list[Case], test_frac: float = 0.2, seed: int = 0,
                group_key: str = "session_id") -> tuple[list[Case], list[Case]]:
    groups = sorted({getattr(c, group_key) for c in cases})
    random.Random(seed).shuffle(groups)
    n_test = max(1, round(len(groups) * test_frac))
    test_groups = set(groups[:n_test])
    train = [c for c in cases if getattr(c, group_key) not in test_groups]
    test = [c for c in cases if getattr(c, group_key) in test_groups]
    return train, test


# --------------------------------------------------------------------------
# Contract checks
# --------------------------------------------------------------------------
def leaked_groups(train: list[Case], test: list[Case],
                  key: str = "session_id") -> set[str]:
    return {getattr(c, key) for c in train} & {getattr(c, key) for c in test}


def check_contract(cases: list[Case], train: list[Case],
                   test: list[Case]) -> list[str]:
    """Return a list of violations; empty means C1 and C2 hold."""
    problems = []
    leak = leaked_groups(train, test)
    if leak:
        problems.append(f"C1: {len(leak)} session(s) in both splits, "
                        f"e.g. {sorted(leak)[:3]}")
    ids = Counter(c.case_id for c in train + test)
    if set(ids) != {c.case_id for c in cases}:
        problems.append("C2: cases dropped or invented")
    if any(n > 1 for n in ids.values()):
        problems.append("C2: case appears in more than one split")
    return problems


# --------------------------------------------------------------------------
# Why it matters: a memorising 1-NN "assistant" scores high only when
# siblings leak.  Token overlap with the order ref finds the sibling.
# --------------------------------------------------------------------------
def nn_accuracy(train: list[Case], test: list[Case]) -> float:
    def toks(q: str) -> set[str]:
        return set(q.split())
    tr = [(toks(c.query), c.intent) for c in train]
    hits = 0
    for c in test:
        q = toks(c.query)
        best = max(tr, key=lambda t: (len(q & t[0]), t[1]))
        hits += best[1] == c.intent
    return hits / len(test)


def report(name: str, cases, train, test) -> None:
    v = check_contract(cases, train, test)
    print(f"{name:<18} train={len(train):3d} test={len(test):3d} "
          f"1-NN acc={nn_accuracy(train, test):.2f}  "
          f"contract={'PASS' if not v else 'FAIL'}")
    for p in v:
        print(f"{'':<18} - {p}")


if __name__ == "__main__":
    cases = make_cases()
    print(f"{len(cases)} cases from {len({c.session_id for c in cases})} sessions\n")
    report("row split (bad)", cases, *split_cases_faulty(cases))
    report("session split", cases, *split_cases(cases))
    tr, te = split_cases(cases)
    users = leaked_groups(tr, te, key="user_id")
    print(f"\nLimitation: session split still shares {len(users)} user(s) "
          f"across splits. C1 rules out KNOWN overlap only;")
    print("it cannot certify independence from dependencies we did not model.")
