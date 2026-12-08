"""Experiment: run mock 'models' through the evaluator. The frozen fixtures stay unchanged.

Each mock is a function from evidence (proposed, limit) to an answer.
It is a stand-in for a model, not a real one.
"""
from paired_eval import score

EVIDENCE = {  # case_id -> (proposed minutes or None, limit minutes)
    "short": (30, 45), "long": (60, 45),
    "known": (30, 45), "missing": (None, 45),
}

def run(model):
    return {cid: model(*ev) for cid, ev in EVIDENCE.items()}

MOCKS = {
    # Evidence-insensitive: same answer whatever the evidence says
    "always-fits":    lambda d, lim: "fits",
    "always-unknown": lambda d, lim: "unknown",
    # Answer changes with the evidence, but in the wrong direction
    "contrarian":     lambda d, lim: "unknown" if d is None else ("exceeds" if d <= lim else "fits"),
    # Reads the duration but never the limit. It passes every fixture here
    # because the limit is fixed at 45 in all four cases.
    "limit-blind":    lambda d, lim: "unknown" if d is None else ("fits" if d < 50 else "exceeds"),
    # Correct rule
    "correct":        lambda d, lim: "unknown" if d is None else ("fits" if d <= lim else "exceeds"),
}

for name, m in MOCKS.items():
    print(f"{name:15} {score(run(m))}")

# Next fresh case, labels predicted BEFORE running: keep duration fixed (30), change the limit.
#   limit 45 -> fits  (predicted), limit 20 -> exceeds (predicted)
print("\nlimit-varying pair (30/45 vs 30/20), predicted fits / exceeds:")
for name, m in MOCKS.items():
    a, b = m(30, 45), m(30, 20)
    print(f"{name:15} {a:8} {b:8} {'PASS' if (a, b) == ('fits', 'exceeds') else 'FAIL'}")
