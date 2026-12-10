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
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from split_cases import split_cases as partition_cases

CLAIM = "session-disjoint; users may overlap"
FROZEN_TEST_SESSIONS = Path(__file__).resolve().parent / "data" / "test_sessions.txt"


class EvaluationError(ValueError):
    """The evaluation contract failed; no score may be produced."""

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
                *, group_key: str) -> tuple[list[Case], list[Case]]:
    """Exploratory group split; the evaluation runner uses frozen membership."""
    groups = sorted({getattr(c, group_key) for c in cases})
    random.Random(seed).shuffle(groups)
    n_test = max(1, round(len(groups) * test_frac))
    test_groups = set(groups[:n_test])
    train = [c for c in cases if getattr(c, group_key) not in test_groups]
    test = [c for c in cases if getattr(c, group_key) in test_groups]
    return train, test


def load_test_sessions(path: Path | None = None) -> frozenset[str]:
    """Read the required membership file; never generate a fallback split."""
    path = FROZEN_TEST_SESSIONS if path is None else path
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines:
        raise EvaluationError("test session file is empty")
    sessions: set[str] = set()
    for number, line in enumerate(lines, 1):
        session = line.strip()
        if not session:
            raise EvaluationError(f"blank test session at line {number}")
        if session in sessions:
            raise EvaluationError(f"duplicate test session {session!r}")
        sessions.add(session)
    return frozenset(sessions)


def split_frozen_cases(cases: list[Case],
                       test_sessions: frozenset[str]) -> tuple[list[Case], list[Case]]:
    """Apply supplied membership through the validated metadata splitter."""
    rows = [(c.case_id, c.session_id) for c in cases]
    dev_rows, test_rows = partition_cases(rows, test_sessions)
    by_id = {c.case_id: c for c in cases}
    return ([by_id[cid] for cid, _ in dev_rows],
            [by_id[cid] for cid, _ in test_rows])


# --------------------------------------------------------------------------
# Contract checks
# --------------------------------------------------------------------------
def leaked_groups(train: list[Case], test: list[Case],
                  key: str = "session_id") -> set[str]:
    return {getattr(c, key) for c in train} & {getattr(c, key) for c in test}


def check_contract(cases: list[Case], train: list[Case],
                   test: list[Case]) -> list[str]:
    """Check session separation, exact case preservation and usable sizes."""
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
    if len({c.case_id for c in cases}) != len(cases):
        problems.append("C2: duplicate case IDs in source data")
    originals = {c.case_id: c for c in cases}
    if any(originals.get(c.case_id) != c for c in train + test):
        problems.append("C2: partition contains altered or invented cases")
    if not train or not test:
        problems.append("evaluation requires nonempty development and test sets")
    return problems


# --------------------------------------------------------------------------
# Why it matters: a memorising 1-NN "assistant" scores high only when
# siblings leak.  Token overlap with the order ref finds the sibling.
# --------------------------------------------------------------------------
def _score_accuracy(train: list[Case], test: list[Case]) -> float:
    """Internal arithmetic; call nn_accuracy for validated evaluation."""
    def toks(q: str) -> set[str]:
        return set(q.split())
    tr = [(toks(c.query), c.intent) for c in train]
    hits = 0
    for c in test:
        q = toks(c.query)
        best = max(tr, key=lambda t: (len(q & t[0]), t[1]))
        hits += best[1] == c.intent
    return hits / len(test)


def nn_accuracy(cases: list[Case], train: list[Case], test: list[Case],
                *, test_sessions: frozenset[str]) -> float:
    """Fail closed before invoking the scorer, including membership checks."""
    # Validates metadata and rejects unknown/empty/duplicate IDs. Reconstructing
    # the expected partition does not fit the model or inspect its score.
    split_frozen_cases(cases, test_sessions)
    problems = check_contract(cases, train, test)
    if {c.session_id for c in test} != test_sessions:
        problems.append("test membership differs from frozen sessions")
    if problems:
        raise EvaluationError("; ".join(problems))
    return _score_accuracy(train, test)


def report(name: str, cases, train, test, *, test_sessions: frozenset[str]) -> None:
    accuracy = nn_accuracy(cases, train, test, test_sessions=test_sessions)
    print(f"{name:<18} train={len(train):3d} test={len(test):3d} "
          f"1-NN acc={accuracy:.2f}  contract=PASS  claim={CLAIM}")


def main() -> int:
    try:
        sessions = load_test_sessions()
        cases = make_cases()
        tr, te = split_frozen_cases(cases, sessions)
        report("frozen sessions", cases, tr, te, test_sessions=sessions)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"BLOCKED: {exc}. No score produced. claim={CLAIM}", file=sys.stderr)
        return 1
    users = leaked_groups(tr, te, key="user_id")
    print(f"\nLimitation: session split still shares {len(users)} user(s) "
          f"across splits. C1 rules out KNOWN overlap only;")
    print("it cannot certify independence from dependencies we did not model.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
