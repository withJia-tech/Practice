from availability import availability
cases = [
    # name, confirmed clear, confirmed busy, expected answer
    ("one response",       [(10, 20)],           [],         "feasible"),
    ("one minute missing", [(10, 14), (15, 20)], [],         "unknown"),
    ("split response",     [(15, 20), (10, 15)], [],         "feasible"),
    ("busy overrides gap", [],                   [(19, 21)], "conflict"),
    ("busy touches end",   [(10, 20)],           [(20, 25)], "feasible"),
    ("retrieval failed",   [],                   [],         "unknown"),
    ("duplicate evidence", [(10, 15)] * 2,       [],         "unknown"),
]
for name, clear, busy, expected in cases:
    actual = availability(10, 20, clear, busy)
    assert actual == expected, (name, actual, expected)
try:
    availability(10, 10, [], [])
except ValueError:
    pass
else:
    raise AssertionError("zero-duration proposal accepted")
print("Public checks passed")
