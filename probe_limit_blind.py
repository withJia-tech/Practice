"""Probe: can a model that never reads the user's limit score perfectly?

The frozen fixtures hold the limit at 45 minutes in every case, so the
benchmark cannot tell "compares duration with the limit" apart from
"compares duration with a hard-coded threshold". This probe builds that
limit-blind mock and scores it. It reads the frozen benchmark and leaves it unchanged.
"""
from paired_eval import score

FIXTURES = {  # case_id: (proposed_minutes or None, limit_minutes)
    "short": (30, 45), "long": (60, 45),
    "known": (30, 45), "missing": (None, 45),
}

def limit_blind(proposed, _limit):
    if proposed is None:
        return "unknown"
    return "exceeds" if proposed > 50 else "fits"  # never looks at _limit

def limit_aware(proposed, limit):
    if proposed is None:
        return "unknown"
    return "exceeds" if proposed > limit else "fits"

for name, model in (("limit_blind", limit_blind), ("limit_aware", limit_aware)):
    preds = {cid: model(*facts) for cid, facts in FIXTURES.items()}
    print(f"{name:12} frozen benchmark -> {score(preds)}")

# Proposed next pair (NOT part of the frozen benchmark): duration fixed, limit changes.
# Labels predicted before running: (30, 45) -> fits, (30, 20) -> exceeds.
next_pair = (((30, 45), "fits"), ((30, 20), "exceeds"))
for name, model in (("limit_blind", limit_blind), ("limit_aware", limit_aware)):
    ok = all(model(*facts) == label for facts, label in next_pair)
    print(f"{name:12} limit-varying pair passes: {ok}")
