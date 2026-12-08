"""Independently reasoned cases, written after reproducing the starter."""
from decision_api import handle

def outcome(body, state):
    try:
        return handle(body, state)
    except BaseException as e:  # surface uncaught failures as data
        return type(e).__name__

EXISTING = {"proposal_id": "existing", "choice": "decline"}
BAD = {
    # Contract: invalid requests return 400. Starter raised RecursionError.
    "deep nesting (top level)": "[" * 100_000 + "]" * 100_000,
    "deep nesting (in value)":
        '{"proposal_id":"p1","choice":' + "[" * 100_000 + "]" * 100_000 + "}",
    # Duplicate key hidden inside an escaped *proposal_id* name.
    "escaped dup proposal_id":
        r'{"proposal_id":"p1","proposal_id":"p2","choice":"accept"}',
    # Duplicate where the first copy holds an invalid type.
    "dup, first invalid": '{"proposal_id":"p1","choice":1,"choice":"decline"}',
    "trailing document": '{"proposal_id":"p1","choice":"accept"} {}',
    "bytes body": b'{"proposal_id":"p1","choice":"accept"}',
}
for name, body in BAD.items():
    state = [dict(EXISTING)]
    got = outcome(body, state)
    assert got == 400, (name, got)
    assert state == [EXISTING], name

# Disabled endpoint must not even parse: 503 for invalid input too, no write.
state = []
assert handle('{"proposal_id":"p1","choice":"decline","choice":"accept"}',
              state, enabled=False) == 503 and state == []
print(f"PASS extra: {len(BAD)} independent invalid cases + disabled-ambiguous")
