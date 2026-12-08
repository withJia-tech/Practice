# Challenge 22: Can you trust the confidence report?

Rubric: **ece-2bin-v1** (frozen before editing). Bins are `[0, 0.5)` and `[0.5, 1]`. For each nonempty bin, take |mean confidence − accuracy| and weight it by bin size / n. Empty bins contribute 0.
Environment: Python 3.13.18, standard library only. Synthetic data only: no connector, model call or persistence.

## First attempt (written before editing)

1. **Claim / invariant:** `ece(rows)` equals ece-2bin-v1 for every valid input, whatever the row order. Invalid input raises `ValueError` and is never partially scored.
2. **Competing explanations for the reassuring `0.0`:**
   - **H1 (the model is calibrated):** the fixtures really are well calibrated.
   - **H2 (the measurement is wrong):** the evaluator lets opposite errors cancel. It averages over *all* rows before taking `abs`, so an over-confident row and an under-confident row net to zero.
3. **Check and predictions:** compute the spec by hand for `[(0.1, T), (0.9, F)]`. Each bin holds one row with a gap of 0.9, so the spec gives 0.9.
   Under H1 the starter's output should match 0.9 (or something close). Under H2 the starter should report 0.0 and fail the public checks.
   **Observed: 0.0. The checks fail on cases 1 and 2. H2 is supported.**
4. **How my claim could be false:** the hand-derived expectations could share an error with my mental model of the spec. Example: putting 0.5 in the low bin, or weighting by bin count instead of by share. My implementation would then "agree" with a wrong oracle. A related risk is that a check suite that cannot discriminate passes a broken evaluator (see finding F2).

## Findings

| ID | Finding | Evidence |
|---|---|---|
| F1 | The starter cancels errors across bins: `abs(mean p − mean acc)` over all rows. | It reports 0.0 on the fixtures; the spec gives 0.9. `check_calibration.py` raises AssertionError on case 1. |
| F2 | **The public checks barely discriminate.** The starter passes 6 of the 8 numeric cases (3–8) and all 9 invalid cases. Case 7 passes only by coincidence: every row is wrong, so nothing cancels. The reversal check cannot catch this defect, because the starter is also order-invariant. | The per-case run is in the session log. Only cases 1 and 2 reject the starter. |
| F3 | My counterexample CX-A (unequal bins, not in the public set) independently rejects the starter: 0.2 vs 11/15. CX-B checks the 0.4999 / 0.5 boundary: the starter gives 0.00005, the spec gives 0.50005. | `check_counterexamples.py` failed before the repair and passes after it. |
| F4 | **CX-C: the metric can be gamed.** A spec-correct two-bin ECE of **0** can coexist with recommendations made at confidence 1.0 being wrong **half** the time. This is not a code bug; it is what two bins cannot see. | `check_counterexamples.py` (CX-C diagnostic). |

## Results

| Artifact | sha256 (first 12) | Result |
|---|---|---|
| `calibration_starter.py` (baseline, verbatim) | `8fd691df0b09` | Rejected by public case 1 and by CX-A |
| `calibration.py` (repaired; only `ece` replaced, plus a `RUBRIC` tag) | `3702e72878ec` | PASS on public checks and on the learner counterexamples |
| `check_calibration.py` (public, verbatim) | `4655184abfd7` | PASS: 8 cases, their reversed orders, 9 invalid cases, recovery |
| `check_counterexamples.py` (mine) | `8b1280524fd4` | PASS: 3 counterexamples × 3 orders |
| `operate_report.py` (gate drill) | `21682d6f2abd` | starter → `unavailable, ece None`; repaired → `available, 0.9` |

Commit: see `git log` on branch `claude/calibration-evaluator-repair-n3j54z`.

## Operation drill

`operate_report.py` re-runs hand-derived gate cases on every call, and treats any mismatch or exception as a reason to suppress. Against the starter, the gate fires and `report(..., enabled=False)` returns `{'status': 'unavailable', 'ece': None}`, with no number leaked. Against the repaired module, the gate passes and the report is re-enabled at 0.9. The drill is stateless, so there is nothing to restore.

## Five-line handoff

1. **What failed:** the starter evaluator took `abs()` after pooling every row, so over-confident and under-confident errors cancelled. It reported ECE 0.0 for a pair whose spec value is 0.9.
2. **Evidence:** public case 1 fails on the starter, and so does my independent CX-A (0.2 vs 11/15). The repaired `ece` (3702e72878ec) passes 8 public cases, their reversals, 9 invalid inputs, 3 learner counterexamples in 3 orders, and the suppression drill.
3. **Implication:** the old 0.0 was a measurement artifact, not evidence of calibration. Separately, a *correct* two-bin ECE can still be 0 while recommendations at confidence 1.0 are wrong half the time (CX-C).
4. **Decision:** **RELEASE the repaired evaluator for this local exercise only.** **HOLD** any use of the score as a reason to trust Getai recommendations. Confidence never stands in for missing calendar evidence, and the human keeps accept / override / decline.
5. **Remaining uncertainty:** whether the correctness labels are valid, population calibration (11 hand-built cases are not a sample), and live integration were all unassessed. The public suite is weakly discriminating (F2); no fresh or hidden cases were run.

## Reflection

A low two-bin ECE averages over everything inside `[0.5, 1]`. A person deciding whether to accept a recommendation sees one confidence for one recommendation, not a bin average. The score can hide:

- **Miscalibration at the extremes** (CX-C): "100% sure" claims can be wrong half the time while 0.5 claims are under-confident, and the two net to zero inside the bin.
- **Which errors happen.** A wrong "feasible" (an invented availability) costs far more than a wrong "unknown", but ECE weights them equally.
- **Subgroup failure.** The score can be fine on average and bad precisely on the retrieval-failed cases that matter.
- **Label validity.** ECE only measures agreement with the `correct` labels. If the labels are wrong, a perfect score means nothing.
- **Sample size.** With so few rows, a single flipped label moves the score by a large amount.

More bins could expose CX-C, but only with enough data and a versioned rubric comparison (`ece-Nbin-v2` vs v1). More bins are not an automatic improvement.
