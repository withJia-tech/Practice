"""Operation drill: an independently verified score mismatch suppresses the report.

Stateless: the gate re-derives `enabled` from the checks on every run.
No durable state exists to restore; recovery == suppression.
"""
import importlib
from math import isclose

# Independently specified (hand-derived from ece-2bin-v1), never from code output.
GATE_CASES = [
    ([(0.1, True), (0.9, False)], 0.9),
    ([(0.2, True), (0.4, True), (0.8, False)], 11 / 15),
    ([(0.4999, True), (0.5, False)], 0.50005),
]

def gate(mod):
    """Return (enabled, reason). Any mismatch or exception -> suppress."""
    try:
        for rows, expected in GATE_CASES:
            got = mod.ece(rows)
            if not isclose(got, expected, abs_tol=1e-12):
                return False, f"mismatch on {rows}: got {got!r}, expected {expected!r}"
    except Exception as e:  # a crashing evaluator is also untrustworthy
        return False, f"error: {e!r}"
    return True, "all gate cases match"

FIXTURES = [(0.1, True), (0.9, False)]
for name in ("calibration_starter", "calibration"):
    mod = importlib.import_module(name)
    enabled, reason = gate(mod)
    out = mod.report(FIXTURES, enabled=enabled)
    if not enabled:
        assert out == {"status": "unavailable", "ece": None}, out
    else:
        assert out["status"] == "available" and isclose(out["ece"], 0.9), out
    print(f"{name:20s} enabled={enabled!s:5s} -> {out}   [{reason}]")
