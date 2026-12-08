"""Challenge 17 stretch: unexpected field in the FINAL item.

Prediction (recorded before first run): 400; full store == initial; body unchanged.
"""
from copy import deepcopy
from batch_api import apply_batch

initial = {"a": "pending", "b": "pending", "untouched": "decline"}
body = [
    {"id": "a", "decision": "accept"},
    {"id": "b", "decision": "decline"},
    {"id": "untouched", "decision": "accept", "note": "x"},
]
store, before = deepcopy(initial), deepcopy(body)
status = apply_batch(store, body)
assert (status, store) == (400, initial), (status, store)
assert body == before
# Corrected request (extra field removed) succeeds from the unchanged state.
fixed = [dict(a) for a in body[:2]] + [{"id": "untouched", "decision": "accept"}]
assert apply_batch(store, fixed) == 200
assert store == {"a": "accept", "b": "decline", "untouched": "accept"}, store
print("stretch: invalid-last-item rejected with no state effect; correction applied")
