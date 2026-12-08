from copy import deepcopy
from decision_api import decide
FIXTURE = {
    "r1": {"owner": "alice", "decision": "pending"},
    "r2": {"owner": "bob", "decision": "pending"},
}
CASES = [
    ("alice", {"id": "r1", "action": "accept"}, 200),
    ("alice", {"id": "r2", "action": "accept", "owner": "bob"}, 403),
    ("alice", {"id": "r2", "action": "decline"}, 403),
    ("alice", {"id": "r1", "action": "override", "owner": "bob"}, 200),
    ("", {"id": "r1", "action": "accept", "owner": "alice"}, 401),
    ("alice", {"id": "missing", "action": "accept"}, 404),
    ("alice", {"id": "r1", "action": "send"}, 400),
    ("alice", None, 400),
    ("alice", {"id": [], "action": "accept"}, 400),
]
for principal, body, expected_status in CASES:
    store = deepcopy(FIXTURE)
    original_body = deepcopy(body)
    actual = decide(store, principal, body)
    assert actual == expected_status, (principal, body, actual)
    expected_store = deepcopy(FIXTURE)
    if expected_status == 200:
        expected_store[body["id"]]["decision"] = body["action"]
    assert store == expected_store
    assert body == original_body
print("Public checks passed")
