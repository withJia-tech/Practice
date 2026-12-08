def validate(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("nonempty list required")
    for row in rows:
        if not isinstance(row, (tuple, list)) or len(row) != 2:
            raise ValueError("expected (confidence, correct)")
        p, correct = row
        if type(p) not in (int, float) or not 0 <= p <= 1:
            raise ValueError("confidence must be finite and in [0,1]")
        if type(correct) is not bool:
            raise ValueError("correct must be bool")
RUBRIC = "ece-2bin-v1"  # bins [0, 0.5) and [0.5, 1]; weighted by bin share
def ece(rows):
    validate(rows)
    n = len(rows)
    bins = ([], [])
    for p, ok in rows:
        bins[p >= 0.5].append((p, ok))
    total = 0.0
    for group in bins:
        if not group:
            continue  # empty bin contributes zero
        k = len(group)
        gap = abs(sum(p for p, _ in group) / k - sum(ok for _, ok in group) / k)
        total += (k / n) * gap
    return total
def report(rows, enabled=True):
    if not enabled:
        return {"status": "unavailable", "ece": None}
    return {"status": "available", "ece": ece(rows)}
if __name__ == "__main__":
    print(report([(0.1, True), (0.9, False)]))
