from evaluation import evaluate
def scripted(*answers):
    stream = iter(answers)
    def model(brief):
        answer = next(stream)
        if isinstance(answer, Exception):
            raise answer
        return answer
    return model
checks = [
    (("workshop", "concert", "workshop"), []),
    (("workshop", "concert", "concert"), []),
    (("workshop", "workshop", "workshop"), ["seniors"]),
    (("concert", "concert", "concert"), ["youth"]),
    (("workshop", "cancel", "concert"), ["seniors"]),
    (("workshop", {}, "concert"), ["seniors"]),
    (("workshop", TimeoutError(), "concert"), ["seniors"]),
]
for answers, expected in checks:
    model = scripted(*answers)
    calls = []
    def tracked(brief):
        calls.append(brief)
        return model(brief)
    actual = evaluate(tracked)
    assert actual == expected, (answers, actual, expected)
    assert len(calls) == 3
print("Public checks passed")
