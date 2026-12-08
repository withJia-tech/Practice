from challenge import compare
EXPECTED = {
    ("A", "A"): "review",    ("A", "B"): "baseline",
    ("A", "tie"): "review",  ("B", "A"): "candidate",
    ("B", "B"): "review",    ("B", "tie"): "review",
    ("tie", "A"): "review",  ("tie", "B"): "review",
    ("tie", "tie"): "tie",
}
for votes, expected in EXPECTED.items():
    answers, calls = iter(votes), []
    def judge(a, b):
        calls.append((a, b))
        return next(answers)
    assert compare("old", "new", judge) == expected, votes
    assert calls == [("old", "new"), ("new", "old")]
def raises(error, action):
    try:
        action()
    except error:
        return
    raise AssertionError(f"Expected {error.__name__}")
for bad in (None, True, 1, {}, "a", " A ", ""):
    for votes in ((bad, "A"), ("A", bad)):
        answers = iter(votes)
        raises(ValueError, lambda: compare(
            "old", "new", lambda a, b: next(answers)))
for pair in (("", "new"), ("old", " "), (None, "new"),
             ("old", 3), ("same", "same")):
    def forbidden(a, b):
        raise AssertionError("Invalid input reached judge")
    raises(ValueError, lambda: compare(*pair, forbidden))
def unavailable(a, b):
    raise RuntimeError("Judge unavailable")
raises(RuntimeError, lambda: compare("old", "new", unavailable))
print("All checks passed")
