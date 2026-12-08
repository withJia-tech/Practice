PAIRS = (
    (("short", "fits"), ("long", "exceeds")),
    (("known", "fits"), ("missing", "unknown")),
)
def score(predictions):
    ids = {case_id for pair in PAIRS for case_id, _ in pair}
    if type(predictions) is not dict or not set(predictions) <= ids:
        raise ValueError("invalid prediction map")
    passed = 0
    for pair in PAIRS:
        correct = [
            predictions.get(case_id) == expected
            for case_id, expected in pair
        ]
        passed += all(correct)
    return passed, len(PAIRS)
