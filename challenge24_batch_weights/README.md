# Challenge 24 — batching must not change a request's weights

Contract: **request-weights-v1** · Python 3.13.18 (reference ran on 3.12.16) · no dependencies

## ⚠ Disagreements with the brief (read first)

1. **The public checks don't prove batch independence.** Two broken
   implementations pass `check_weights.py` unchanged (table below).
   `global_max` is *literally batch-dependent*: a request scored `[0, 0]`
   gets `[0.5, 0.5]` alone but raises `ZeroDivisionError` once a request
   scored `[1000, 0]` joins the batch. The public batching checks use only
   small, well-scaled scores, so they can't tell "row-local" from "row-local
   in exact arithmetic but coupled through floating-point underflow".
   The real argument for independence is structural: in the fix, output row
   *i* is computed from `scores[i]` alone (`[softmax(row) for row in scores]`).
   The tests back that up; they don't replace it.
2. **Contract items 2 and 3 conflict at the batch level.** Item 3 rejects
   ragged or invalid matrices *as a whole*. So one bad request (a NaN, or
   just a different number of candidates) turns every other request's
   weights into a `ValueError`. That's another request changing my result,
   just through an exception rather than a number. Requests with
   different candidate sets can't be batched at all.
   **Implication:** if the demo batches, "ranking unavailable" covers the
   whole batch, not only the affected request. Processing requests one at a
   time (the brief's alternative) keeps failures isolated. I left v1's
   validation alone because item 3 mandates it. This belongs in v2.

## Baseline → correction

| | `weights([[log 3, 0], [0, 0]])` | public checks |
|---|---|---|
| Starter (`weights_starter.py`, kept verbatim) | `[[0.75, 0.5], [0.25, 0.5]]` | FAIL (AssertionError, case 2) |
| Fix (`weights.py`, only `weights` changed) | `[[0.75, 0.25], [0.5, 0.5]]` | PASS |

The starter applied softmax **down columns**, comparing requests within one
perspective. That's CLIP's *other* axis, the text→image direction of the
symmetric loss: "which request best fits this perspective?" The contract asks
the row question: "which perspective best fits this request?"

Pre-edit experiment (`00_first_attempt.md`): request A alone gave
`[[1.0, 1.0]]` (row sums to 2), and `starter(S) == T(rowsoftmax(T(S)))`.
That confirmed the wrong-axis cause and ruled out the cross-request
normaliser cause *for the starter*. The normaliser failure mode is still
real, though. It's the `global_max` mutant below.

## Mutation results (`python3 mutants.py`)

Public checker run byte-for-byte unchanged against each variant:

| variant | public `check_weights.py` | my `check_weights_extra.py` |
|---|---|---|
| fix (row softmax) | PASS | PASS |
| starter (column softmax) | FAIL AssertionError | FAIL |
| uniform | FAIL AssertionError | FAIL |
| **global_max shift** | **PASS** | FAIL ZeroDivisionError |
| **shift_by_min** | **PASS** | FAIL OverflowError |
| no_shift | FAIL OverflowError | FAIL |

Uniform output passes case 1 (`[[0,0],[0,0]]`, every row sums to 1) and is
rejected by case 2's 3:1 oracle, as the brief intended.

My counterexamples (`check_weights_extra.py`):
- Quiet request `[0,0]` batched with loud `[1000,0]` must still be `[.5,.5]`.
- A wide row `[1000, -1000]` → `[1, 0]`, and its mirror.
- Exact `Fraction` oracle: scores `log 2, log 1, log 5` → `2/8, 1/8, 5/8`.
- Ties and order kept within a mixed batch.
- Documented coupling: a batch containing one ragged or NaN row raises.

## What was and wasn't tested
- Tested: 7 public numeric cases with input preservation, 5 public
  transformations, 8 public invalid inputs, 5 extra checks, 6 variants.
- **Not tested:** any model or real scorer, live integration, the UI, and
  the "ranking unavailable" recovery (specified below, not implemented).
- The visible cases are development checks, not fresh evaluation data.
  The reference solution appeared in the same brief, so this repair
  isn't independent of it. My extra counterexamples and the mutants were
  my own additions.

## Recovery (specification only, untested)
If a batching discrepancy is detected (a row's batched weights differ from
the same row computed alone, or `weights` raises), suppress the affected
ranking and show **"ranking unavailable"**. Never fabricate or reuse a
recommendation. Never touch calendar status (feasible/conflict/unknown is
separate). In a batch, "affected" means **every request in the batch**
(see disagreement 2).

## Decision
**Release to the local demo** with request-weights-v1. Preferred call
pattern: one request per call. A weight is relative to its candidate set.
It isn't calibrated confidence, calendar availability or permission to act.
The human still owns accept/override/decline.

## Five lines
- **What failed:** the starter normalised down columns, so each request's weights depended on the other requests in the batch.
- **Evidence:** A alone gave `[[1,1]]`; the batch gave `[[.75,.5],[.25,.5]]`. After the fix: `[[.75,.25],[.5,.5]]`, public PASS, extra PASS, and every mutant except the two blind spots rejected by the public checks.
- **Implication:** row-local maths fixes the numbers, but the public checks miss float-level coupling, and batch-scoped validation still couples requests through errors.
- **Decision:** release v1 to the local demo, calling one request at a time. Carry per-request validation into v2.
- **Uncertainty:** real scorer quality, production scale, and the UI recovery path are all unassessed.

## Reflection
A request's weights answer "how should *this* request's attention split
across *its* candidates?" Another request contributes no candidates and
no scores to that question, so including it can't legitimately change the
answer. If it does, the function is answering a different question.
Adding a **candidate perspective** changes the question itself: the
denominator Σₖ e^{sₖ} gains a term. Every existing weight shrinks, while
the *ratios* between the old candidates (e^{sᵢ−sⱼ}) stay fixed. For example,
`[log 3, 0]` → `[.75, .25]` becomes `[log 3, 0, 0]` → `[.6, .2, .2]`, and
3:1 is still 3:1. That's why weights are relative to the candidate set and
aren't confidence.
