from copy import deepcopy
from batch_api import apply_batch
def check(apply_batch):
    def item(key, decision):
        return {"id": key, "decision": decision}
    initial = {"a": "pending", "b": "pending", "untouched": "decline"}
    cases = [
        ([item("a", "accept"), item("b", "decline")], 200,
         {"a": "accept", "b": "decline", "untouched": "decline"}),
        ([item("a", "override")], 200,
         {"a": "override", "b": "pending", "untouched": "decline"}),
        ([item("a", "accept"), item("b", "schedule")], 400, initial),
        ([item("a", "accept"), item("missing", "decline")], 404, initial),
        ([item("a", "accept"), item("a", "decline")], 400, initial),
        ([item("a", "accept"), {"id": "b"}], 400, initial),
        ([item("a", "accept"), item("b", True)], 400, initial),
        ([], 400, initial),
        (None, 400, initial),
    ]
    for body, status, expected in cases:
        store = deepcopy(initial)
        before = deepcopy(body)
        actual = apply_batch(store, body)
        assert (actual, store) == (status, expected), (actual, store)
        assert body == before
    store = deepcopy(initial)
    assert apply_batch(
        store, [item("a", "accept"), item("b", "bad")]
    ) == 400
    assert store == initial
    assert apply_batch(
        store, [item("a", "accept"), item("b", "decline")]
    ) == 200
    assert store == cases[0][2]
    print("9 cases + corrected-request recovery passed")
check(apply_batch)
