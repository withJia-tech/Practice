"""Phase 3: predict later intents from the first k turns of an unseen session.

Claim (D3, approved by the project owner): "Given the first k turns of an
unseen session, predicts later intents; sessions disjoint, users may overlap."

Phase 1 data (`leakage_demo.make_cases`) is left untouched so its frozen result
stays reproducible. This module generates its own synthetic turns, in which
intent can change between turns (D4). Revealed turns carry their text only,
never their intent labels (D4). The test sessions are the frozen 12 in
`data/test_sessions.txt`, chosen before any phase 3 result existed.

Generator assumptions (synthetic, not measured from real shoppers):
  - after the first turn, intent changes with probability SHIFT_PROB;
  - a turn that changes intent states it outright (an explicit template);
  - any other turn is explicit with probability EXPLICIT_PROB, else vague.

Python 3.10+, standard library only.  Run:  python phase3.py
"""

from __future__ import annotations

import random
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from leakage_demo import INTENTS, PRODUCTS, TEMPLATES, VAGUE
from split_cases import split_cases

SHIFT_PROB = 0.3
EXPLICIT_PROB = 0.3
FROZEN = Path(__file__).with_name("data") / "test_sessions.txt"
CLAIM = ("Given the first k turns of an unseen session, predicts later "
         "intents; sessions disjoint, users may overlap.")


@dataclass(frozen=True)
class Turn:
    case_id: str
    session_id: str
    user_id: str
    turn: int
    query: str
    intent: str


@dataclass(frozen=True)
class RevealedTurn:
    """A revealed turn: text only. It has no intent field, so none can leak."""
    case_id: str
    session_id: str
    turn: int
    query: str


def make_turns(n_sessions: int = 60, seed: int = 0,
               shift_prob: float = SHIFT_PROB) -> list[Turn]:
    if not 0 <= shift_prob <= 1:
        raise ValueError(f"shift_prob must be in [0, 1], got {shift_prob!r}")
    rng = random.Random(seed)
    turns: list[Turn] = []
    for s in range(n_sessions):
        sid, uid = f"S{s:03d}", f"U{s // 3:03d}"
        intent = rng.choice(INTENTS)
        product = rng.choice(PRODUCTS)
        ref = f"ord{rng.randrange(10**6):06d}"
        for k in range(rng.randint(2, 5)):
            shifted = k > 0 and rng.random() < shift_prob
            if shifted:
                intent = rng.choice([i for i in INTENTS if i != intent])
            explicit = shifted or rng.random() < EXPLICIT_PROB
            pool = TEMPLATES[intent] if explicit else VAGUE
            q = rng.choice(pool).format(p=product)
            turns.append(Turn(f"{sid}-{k}", sid, uid, k, f"{q} {ref}", intent))
    return turns


def load_frozen(path: Path = FROZEN) -> set[str]:
    with open(path, encoding="utf-8") as f:
        return {line.strip() for line in f if line.strip()}


def reveal_first_k(rows: list[Turn], test_sessions: set[str], k: int
                   ) -> tuple[list[Turn], list[RevealedTurn], list[Turn]]:
    """Return (train, revealed, targets).

    train     every turn of the sessions not in test_sessions, with labels
    revealed  the first k turns of each test session, text only
    targets   the remaining turns of each test session, to be predicted

    Input order is kept. Inputs are not modified. Raises ValueError on a bad k,
    malformed rows, turns that are not numbered 0..n-1 within a session, or
    anything split_cases rejects (bad IDs, duplicates, unknown sessions).
    """
    if isinstance(k, bool) or not isinstance(k, int) or k < 0:
        raise ValueError(f"k must be a non-negative int, got {k!r}")
    if not isinstance(rows, list) or not all(isinstance(r, Turn) for r in rows):
        raise ValueError("rows must be a list of Turn")
    numbers: dict[str, list[int]] = {}
    for r in rows:
        if isinstance(r.turn, bool) or not isinstance(r.turn, int):
            raise ValueError(f"{r.case_id!r}: turn must be an int")
        numbers.setdefault(r.session_id, []).append(r.turn)
    for sid, ns in numbers.items():
        if sorted(ns) != list(range(len(ns))):
            raise ValueError(f"session {sid!r}: turns must be 0..n-1, got {ns}")

    # Session-level split goes through the validated Phase 1 function.
    _, test = split_cases([(r.case_id, r.session_id) for r in rows],
                          test_sessions)
    test_ids = {case_id for case_id, _ in test}
    train = [r for r in rows if r.case_id not in test_ids]
    revealed = [RevealedTurn(r.case_id, r.session_id, r.turn, r.query)
                for r in rows if r.case_id in test_ids and r.turn < k]
    targets = [r for r in rows if r.case_id in test_ids and r.turn >= k]
    return train, revealed, targets


def check_reveal(train, revealed, targets, k: int) -> list[str]:
    """Return contract violations; empty means the reveal is clean."""
    problems = []
    train_s = {t.session_id for t in train}
    test_s = {t.session_id for t in revealed} | {t.session_id for t in targets}
    if train_s & test_s:
        problems.append(f"session in train and test: {sorted(train_s & test_s)[:3]}")
    if any(r.turn >= k for r in revealed):
        problems.append("a revealed turn is at or after turn k")
    if any(t.turn < k for t in targets):
        problems.append("a target turn is before turn k")
    if any(hasattr(r, "intent") for r in revealed):
        problems.append("a revealed turn exposes its intent label")
    if {r.case_id for r in revealed} & {t.case_id for t in targets}:
        problems.append("a turn is both revealed and a target")
    return problems


# --------------------------------------------------------------------------
# Predictors. Each sees train (labelled), revealed (text only) and the
# targets' session IDs and turn numbers, never the targets' text or labels.
# --------------------------------------------------------------------------
def _toks(text: str) -> set[str]:
    return set(text.split())


def _nearest_intent(text: str, train: list[Turn]) -> str:
    q = _toks(text)
    return max(train, key=lambda t: len(q & _toks(t.query))).intent


def _most_common(train: list[Turn]) -> str:
    return Counter(t.intent for t in train).most_common(1)[0][0]


def predict_most_common(train, revealed, targets) -> list[str]:
    """Baseline: ignore the session, predict the most common training intent."""
    return [_most_common(train)] * len(targets)


def predict_last_revealed(train, revealed, targets) -> list[str]:
    """Baseline: classify the last revealed turn's text, assume it persists."""
    last: dict[str, RevealedTurn] = {}
    for r in revealed:
        if r.session_id not in last or r.turn > last[r.session_id].turn:
            last[r.session_id] = r
    fallback = _most_common(train)
    guess = {s: _nearest_intent(r.query, train) for s, r in last.items()}
    return [guess.get(t.session_id, fallback) for t in targets]


def predict_all_revealed(train, revealed, targets) -> list[str]:
    """Model: classify all revealed text of the session together."""
    text: dict[str, list[RevealedTurn]] = {}
    for r in revealed:
        text.setdefault(r.session_id, []).append(r)
    fallback = _most_common(train)
    guess = {s: _nearest_intent(" ".join(r.query for r in sorted(rs, key=lambda r: r.turn)), train)
             for s, rs in text.items()}
    return [guess.get(t.session_id, fallback) for t in targets]


PREDICTORS = [
    ("most common intent (baseline)", predict_most_common),
    ("last revealed turn (baseline)", predict_last_revealed),
    ("all revealed turns (model)", predict_all_revealed),
]


def accuracy(targets: list[Turn], preds: list[str]) -> float:
    if not targets:
        raise ValueError("no targets to score")
    return sum(p == t.intent for t, p in zip(targets, preds)) / len(targets)


def session_bootstrap_ci(targets, preds, n: int = 2000, seed: int = 0
                         ) -> tuple[float, float]:
    """95% interval that resamples whole sessions, not single turns."""
    hits: dict[str, list[int]] = {}
    for t, p in zip(targets, preds):
        hits.setdefault(t.session_id, []).append(int(p == t.intent))
    sessions = list(hits)
    rng = random.Random(seed)
    stats = []
    for _ in range(n):
        pick = [rng.choice(sessions) for _ in sessions]
        stats.append(sum(sum(hits[s]) for s in pick) /
                     sum(len(hits[s]) for s in pick))
    stats.sort()
    return stats[int(0.025 * n)], stats[int(0.975 * n) - 1]


def leaky_copy_last_label(rows, test_sessions, k) -> float:
    """FORBIDDEN by D4, shown only for comparison: copy the true label of the
    last revealed turn. This is what the score would be if labels leaked."""
    _, revealed, targets = reveal_first_k(rows, test_sessions, k)
    label = {(r.session_id, r.turn): r.intent for r in rows}
    preds = [label[(t.session_id, k - 1)] for t in targets]
    return accuracy(targets, preds)


if __name__ == "__main__":
    rows = make_turns()
    frozen = load_frozen()
    multi = sum(1 for s in {r.session_id for r in rows}
                if len({r.intent for r in rows if r.session_id == s}) > 1)
    print(f"Claim: {CLAIM}")
    print(f"Data: {len(rows)} turns, {len({r.session_id for r in rows})} sessions, "
          f"{multi} sessions with more than one intent; test sessions: {len(frozen)} (frozen)\n")
    for k in (1, 2):
        train, revealed, targets = reveal_first_k(rows, frozen, k)
        problems = check_reveal(train, revealed, targets, k)
        if problems:
            raise SystemExit(f"contract failed at k={k}: {problems}")
        n_s = len({t.session_id for t in targets})
        print(f"k={k}: {len(targets)} turns to predict from {n_s} sessions "
              f"(train: {len(train)} turns); contract PASS")
        for name, fn in PREDICTORS:
            preds = fn(train, revealed, targets)
            lo, hi = session_bootstrap_ci(targets, preds)
            print(f"  {name:<30} {accuracy(targets, preds):.2f}  "
                  f"95% CI {lo:.2f}-{hi:.2f}")
        print(f"  {'(forbidden) copy true label':<30} "
              f"{leaky_copy_last_label(rows, frozen, k):.2f}  <- if labels leaked\n")
    print("Chance with 4 intents: 0.25. Synthetic data: shows the test setup, "
          "not real shopper behaviour.")
