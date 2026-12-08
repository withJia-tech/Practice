"""Independently authored counterexamples for Challenge 15 (stretch).

The oracle is hand-specified: expected results and invocation lists are
written out. Spend is recomputed from the recorded calls and never read
from the dispatcher.
"""
from cascade import run


def drive(costs, budget, outputs):
    calls = []

    def invoke(i):
        calls.append(i)
        value = outputs[i]
        if isinstance(value, BaseException):
            raise value
        return value

    return run(costs, budget, invoke), calls


class ProviderTimeout(TimeoutError):
    """A subclass of TimeoutError, such as a provider SDK's own timeout type."""


cases = [
    # Timeout, then an unusable answer, uses up the budget exactly. The third
    # provider would succeed but can't be afforded and must never be called.
    ([3, 1, 1], 4, [TimeoutError(), " ", "late"], (None, 4), [0, 1]),
    # A TimeoutError subclass is still a timeout: charged, then fall through.
    ([1, 2], 3, [ProviderTimeout(), "ok"], ("ok", 3), [0, 1]),
    # A nonstring that is truthy (bytes) is unusable but is still charged.
    ([1, 1], 2, [b"ok", "\tok\n"], ("\tok\n", 2), [0, 1]),
]

for costs, budget, outputs, expected, expected_calls in cases:
    result, calls = drive(costs, budget, outputs)
    assert (result, calls) == (expected, expected_calls), (costs, result, calls)
    assert result[1] == sum(costs[i] for i in calls) <= budget

print(f"{len(cases)} extra checks passed")
