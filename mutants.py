"""Test the tests: run check.py, unchanged, against plausible broken evaluators.

Each mutant is a small, realistic bug (or fixture mistake) put into
evaluation.py.  A check suite "catches" a mutant if it raises.  A mutant
that slips through shows a part of the contract the suite cannot see.

Run:  python3 mutants.py
"""

import contextlib
import io
import runpy
import sys
import traceback
import types

import evaluation

GOOD_CASES = evaluation.CASES
KNOWN = {"workshop", "concert"}


def _loop(cases, model, *, judge, on_timeout="continue", brief_for=None):
    failures = []
    for case_id, brief, allowed in cases:
        asked = brief_for(cases) if brief_for else brief
        try:
            choice = model(asked)
        except evaluation.TIMEOUTS:
            if on_timeout == "retry":
                try:
                    choice = model(asked)
                except evaluation.TIMEOUTS:
                    failures.append(case_id)
                    continue
            else:
                failures.append(case_id)
                if on_timeout == "break":
                    break
                continue
        if judge(choice, allowed):
            failures.append(case_id)
    return failures


def correct(c, ok):
    return type(c) is not str or c not in ok


def with_cases(cases):
    return dict(cases=cases)


MUTANTS = {
    "reference (no mutation)":
        dict(judge=correct),
    "starter: any known ID passes":
        dict(judge=lambda c, ok: type(c) is not str or c not in KNOWN),
    "fixture: seniors set copied from either":
        dict(judge=correct, cases=[
            (i, b, KNOWN if i == "seniors" else ok) for i, b, ok in GOOD_CASES]),
    "fixture: tie forced to workshop":
        dict(judge=correct, cases=[
            (i, b, frozenset({"workshop"}) if i == "either" else ok)
            for i, b, ok in GOOD_CASES]),
    "stops after first timeout":
        dict(judge=correct, on_timeout="break"),
    "retries once on timeout":
        dict(judge=correct, on_timeout="retry"),
    "membership checked before type":
        dict(judge=lambda c, ok: c not in ok or type(c) is not str),
    "sends every case the first brief":
        dict(judge=correct, brief_for=lambda cases: cases[0][1]),
    "returns failures sorted, not in order":
        dict(judge=correct, sort=True),
    "normalises output (strip, lower)":
        dict(judge=lambda c, ok: type(c) is not str or c.strip().lower() not in ok),
}


def build_module(spec):
    spec = dict(spec)
    cases = spec.pop("cases", GOOD_CASES)
    sort = spec.pop("sort", False)
    mod = types.ModuleType("evaluation")
    mod.CASES = cases

    def evaluate(model):
        result = _loop(cases, model, **spec)
        return sorted(result) if sort else result

    mod.evaluate = evaluate
    return mod


def run_suite(path, module):
    sys.modules["evaluation"] = module
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            runpy.run_path(path, run_name="__main__")
        return "passed"
    except Exception as exc:  # any raise means the suite caught the mutant
        where = traceback.extract_tb(exc.__traceback__)[-1]
        line = (where.line or "").split(",")[0]
        if isinstance(exc, AssertionError):
            return f"caught by: {line}"
        return f"caught by crash: {type(exc).__name__}"
    finally:
        sys.modules["evaluation"] = evaluation


print("A mutant that passes a suite is a blind spot in that suite.\n")
print(f"{'mutant':<42}{'check.py (public)':<46}check_strict.py")
missed_public = []
for name, spec in MUTANTS.items():
    public = run_suite("check.py", build_module(spec))
    strict = run_suite("check_strict.py", build_module(spec))
    print(f"{name:<42}{public:<46}{strict}")
    if name.startswith("reference"):
        assert public == strict == "passed", "reference must pass both suites"
    elif public == "passed":
        missed_public.append(name)

print(f"\nPublic checks let {len(missed_public)} of {len(MUTANTS) - 1} mutants pass: "
      + "; ".join(missed_public))
