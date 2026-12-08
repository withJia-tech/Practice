from cascade import run
def check(run):
    cases = [
        ([2, 2], 3, [TimeoutError(), "ok"], (None, 2), [0]),
        ([2, 2], 4, [TimeoutError(), "ok"], ("ok", 4), [0, 1]),
        ([2, 2], 4, ["  ask user  ", "unused"],
         ("  ask user  ", 2), [0]),
        ([2], 0, ["ok"], (None, 0), []),
        ([4, 1], 3, ["ok", "ok"], (None, 0), []),
        ([], 3, [], (None, 0), []),
        ([1, 1, 1], 3, [" ", None, "ok"], ("ok", 3), [0, 1, 2]),
        ([1, 1], 2, [TimeoutError(), TimeoutError()],
         (None, 2), [0, 1]),
    ]
    for costs, budget, outputs, expected, expected_calls in cases:
        calls = []
        def invoke(i):
            calls.append(i)
            value = outputs[i]
            if isinstance(value, Exception):
                raise value
            return value
        result = run(costs, budget, invoke)
        assert (result, calls) == (expected, expected_calls), (result, calls)
        assert result[1] == sum(costs[i] for i in calls) <= budget
    for costs, budget in [([1, 0], 3), ([True], 3), ([1], True),
                          ([1], -1), ([1.5], 3), (None, 3)]:
        calls = []
        try:
            run(costs, budget, lambda i: calls.append(i))
        except ValueError:
            pass
        else:
            raise AssertionError("invalid input accepted")
        assert calls == []
    def unexpected(i):
        raise RuntimeError("adapter defect")
    try:
        run([1], 1, unexpected)
    except RuntimeError:
        pass
    else:
        raise AssertionError("unexpected failure hidden")
    print("15 checks passed")
check(run)
