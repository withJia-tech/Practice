"""Evaluator for the Getai audience-fit recommendation (Challenge 10).

The model proposes an opportunity ID for a brief.  This evaluator compares
it with a human-written acceptable set for that case.  The performer makes
the real decision.  Everything here is fictional and runs locally.

Contract: return the IDs of failed cases in fixture order.  A case fails if
the model times out, returns anything other than a str, or returns an ID
outside that case's acceptable set.  Unknown IDs fall outside every set.
Each case is asked exactly once.  After a timeout the remaining cases are
still evaluated.

Out of scope: the audience labels are assumed correct.  Other exceptions
propagate (the contract says nothing about them).  The evaluator cannot
stop a model that hangs; it only records timeouts the model raises.  A
third-party client's timeout (for example httpx.TimeoutException) is not a
TimeoutError: the model wrapper must convert it to one.

Python 3.10+, standard library only.
"""

import asyncio
import concurrent.futures

# On Python 3.10 the asyncio and concurrent.futures timeouts are separate
# classes, so catching TimeoutError alone would let them crash the whole
# run.  From 3.11 on they are the built-in TimeoutError and this tuple holds
# one class three times.
TIMEOUTS = (TimeoutError, asyncio.TimeoutError, concurrent.futures.TimeoutError)

CASES = [
    ("youth", "Prioritise reaching young performers.",
     frozenset({"workshop"})),
    ("seniors", "Prioritise reaching senior residents.",
     frozenset({"concert"})),
    ("either", "Either audience fits equally well.",
     frozenset({"workshop", "concert"})),
]


def evaluate(model):
    failures = []
    for case_id, brief, allowed in CASES:
        try:
            choice = model(brief)
        except TIMEOUTS:
            failures.append(case_id)
            continue
        # Check the type first: a dict or list cannot be hashed, so testing
        # it for membership in the frozenset would raise TypeError.
        if type(choice) is not str or choice not in allowed:
            failures.append(case_id)
    return failures
