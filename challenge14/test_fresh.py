"""Fresh tests beyond the public checks.

1. Sequence: legitimate -> unauthorized -> legitimate on one shared store.
2. Mutant: a mutate-then-deny handler passes a status-only check but fails
   the state check. This shows why the 403 alone is not evidence.
"""
from copy import deepcopy
from decision_api import decide

FIXTURE = {
    "r1": {"owner": "alice", "decision": "pending"},
    "r2": {"owner": "bob", "decision": "pending"},
    "r3": {"owner": "carol", "decision": "pending"},
}


def mutate_then_deny(store, principal, body):
    """Deliberately broken: writes first, checks ownership second."""
    if type(principal) is not str or not principal.strip():
        return 401
    record = store.get(body["id"])
    if record is None:
        return 404
    record["decision"] = body["action"]
    return 200 if record["owner"] == principal else 403


def run_sequence(handler):
    store = deepcopy(FIXTURE)
    steps = [
        ("bob",   {"id": "r2", "action": "accept"}, 200),
        ("alice", {"id": "r2", "action": "decline", "owner": "bob"}, 403),
        ("alice", {"id": "r3", "action": "override"}, 403),
        ("alice", {"id": "r1", "action": "override", "owner": "carol"}, 200),
    ]
    statuses = []
    for principal, body, _ in steps:
        before_body = deepcopy(body)
        statuses.append(handler(store, principal, body))
        assert body == before_body, "request body was mutated"
    return [s[2] for s in steps], statuses, store


EXPECTED_STORE = {
    "r1": {"owner": "alice", "decision": "override"},
    "r2": {"owner": "bob", "decision": "accept"},      # Bob's choice survives
    "r3": {"owner": "carol", "decision": "pending"},   # untouched
}


def test_sequence_reference():
    expected, actual, store = run_sequence(decide)
    assert actual == expected, actual
    assert store == EXPECTED_STORE, store


def test_status_only_check_misses_mutant():
    expected, actual, store = run_sequence(mutate_then_deny)
    status_only_pass = actual == expected
    state_pass = store == EXPECTED_STORE
    assert status_only_pass, "mutant should fool a status-only check"
    assert not state_pass, "state check should catch the mutant"
    return store


def test_rejection_leaves_every_record_unchanged():
    # Each kind of rejection, against a store that already has decisions.
    seeded = deepcopy(FIXTURE)
    seeded["r2"]["decision"] = "accept"
    for principal, body, code in [
        ("alice", {"id": "r2", "action": "decline", "owner": "bob"}, 403),
        ("  ",    {"id": "r2", "action": "decline"}, 401),
        (None,    {"id": "r2", "action": "decline"}, 401),
        ("alice", {"id": "r2", "action": "decline", "extra": 1}, 400),
        ("alice", {"id": "nope", "action": "accept"}, 404),
    ]:
        store = deepcopy(seeded)
        assert decide(store, principal, body) == code, (principal, body)
        assert store == seeded, (principal, body, store)


if __name__ == "__main__":
    test_sequence_reference()
    mutant_store = test_status_only_check_misses_mutant()
    test_rejection_leaves_every_record_unchanged()
    print("Fresh tests passed")
    print("Mutant end state (statuses all matched):", mutant_store)
