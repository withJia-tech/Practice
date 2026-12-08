from paired_eval import score
perfect = dict(
    short="fits", long="exceeds", known="fits", missing="unknown"
)
cases = [
    (perfect, (2, 2)),
    (dict.fromkeys(perfect, "fits"), (0, 2)),
    (dict(short="fits", long="exceeds"), (1, 2)),
    (dict(short="exceeds", long="fits",
          known="unknown", missing="fits"), (0, 2)),
    ({}, (0, 2)),
    (dict(short="fits", long=None,
          known="fits", missing="unknown"), (1, 2)),
    (dict(short="fits", long={},
          known="fits", missing="unknown"), (1, 2)),
]
for predictions, expected in cases:
    actual = score(predictions)
    assert actual == expected, (predictions, actual, expected)
assert score(dict(reversed(list(perfect.items())))) == (2, 2)
for bad in ([], {"extra": "fits"}):
    try:
        score(bad)
    except ValueError:
        continue
    raise AssertionError(f"Accepted invalid input: {bad}")
print("Public checks passed")
