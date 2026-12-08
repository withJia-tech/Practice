"""Learner counterexamples for ece-2bin-v1 (written before the repair).

Expected values are derived by hand from the frozen spec, not from code:
  bins [0, 0.5) and [0.5, 1]; per nonempty bin |mean(p) - accuracy|,
  weighted by bin_size / n; empty bins contribute zero.

CX-A  unequal bins, not in the public set, starter-killing
      low  = {0.2 T, 0.4 T}: mean 0.3, acc 1   -> gap 0.7 * 2/3 = 7/15
      high = {0.8 F}:        mean 0.8, acc 0   -> gap 0.8 * 1/3 = 4/15
      ECE = 11/15          (starter: |1.4/3 - 2/3| = 0.2)
CX-B  boundary: 0.4999 must land in the LOW bin, 0.5 in the HIGH bin
      low  = {0.4999 T}: gap 0.5001 * 1/2 ; high = {0.5 F}: gap 0.5 * 1/2
      ECE = 0.50005        (starter: |0.49995 - 0.5| = 0.00005)
CX-C  concealment: spec-correct ECE is 0, yet every 100%-confident
      recommendation is wrong half the time.
      high = {0.5 T, 0.5 T, 1.0 F, 1.0 T}: mean 0.75, acc 0.75 -> ECE = 0
      This is NOT an implementation bug; it is what the metric cannot see.
"""
from math import isclose
from calibration import ece

CX = {
    "CX-A": ([(0.2, True), (0.4, True), (0.8, False)], 11 / 15),
    "CX-B": ([(0.4999, True), (0.5, False)], 0.50005),
    "CX-C": ([(0.5, True), (0.5, True), (1.0, False), (1.0, True)], 0.0),
}

for name, (rows, expected) in CX.items():
    for order in (rows, rows[::-1], rows[1:] + rows[:1]):
        got = ece(order)
        assert isclose(got, expected, abs_tol=1e-12), (name, order, got, expected)

# CX-C diagnostic: a finer, per-confidence-level view exposes what 2 bins hide.
rows = CX["CX-C"][0]
certain = [ok for p, ok in rows if p == 1.0]
gap_at_certain = abs(1.0 - sum(certain) / len(certain))
assert isclose(gap_at_certain, 0.5), gap_at_certain

# Input must not be mutated or silently shortened.
snapshot = list(rows)
ece(rows)
assert rows == snapshot

print("PASS: 3 learner counterexamples x 3 orders; CX-C hides a 0.5 gap at p=1.0")
