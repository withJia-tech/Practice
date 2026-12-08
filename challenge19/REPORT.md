# Challenge 19: pass@k sampling semantics (a measurement fix)

Predictions: `PREDICTIONS.md`, committed before any code ran. Raw output from each version:
`starter_output.txt` and `repaired_output.txt`. The original starter is kept as `metric_starter.py`.

| input (n,c,k) | starter (with replacement) | repaired (without replacement) | oracle |
|---|---|---|---|
| (4,1,2) | 7/16 | **1/2** | 1/2 |
| (4,2,2) | 3/4 | **5/6** | 5/6 |
| (4,1,4) | 175/256 | **1** | 1 |
| check_metric.py | AssertionError, exit 1 | 168 + 2 + 8 passed, exit 0 | — |

Every prediction matched. The starter's formula is valid arithmetic for a different experiment
(drawing with replacement). Across all 168 oracle cases it is wrong in 91 and never too high, so it
always *understates* the score. The largest gap is about 0.34, at (7,1,7). It also breaks
boundary rule 4: when every attempt is selected, the score must be 1.

**This fixes how the score was measured. It does not show that the model got better.**
These are visible development cases, not a held-out evaluation.

## Reflection: is the recommendation the user actually saw a passing one?
pass@k says a passing alternative *existed*. To know whether the user got one, record which
attempt the selector actually showed for each commitment, and score **that** attempt against
the frozen rubric (pass@1 of the selector, on fresh labelled alternatives). Report it next to
pass@k. The gap between them is the selection loss. Chen et al. make the same split: they treat
pass@k and choosing a sample (mean log-probability ranking) as separate problems.

## Closing chain
- **Failure:** the starter used the with-replacement formula 1-((n-c)/n)^k for a contract that says
  distinct attempts. It gives 7/16 where the answer is 1/2.
- **Evidence:** independent enumeration over n≤7 rejected the starter on its first assert.
  The repair passes 168 enumerated cases, 2 worked examples and 8 invalid inputs on Python 3.13.18.
  (The reference result came from 3.12.14.)
- **Implication:** any benchmark number from the starter is biased downward, by an amount that
  depends on (n,c,k). If two runs used different n or k, comparing them mixes up the formula
  error with any real change.
- **Decision:** **Release** the local metric fix. **Hold** every benchmark comparison made with the
  old formula. Recompute from the stored (n,c,k) counts, then interpret any differences.
- **Uncertainty:** the rubric labels are assumed to be accurate. The selector's real choice is not
  measured. This number does not predict the next k live calls unless future sampling follows the
  same distinct-uniform procedure. If the sampling policy changes, the metric spec must change too.

**Getai's >200-humans goal:** this makes it clearer who owns the evaluation. It is not evidence
that any human has adopted anything.

**Evidence record:** Claim: the metric matches selection of distinct attempts. Check: enumeration,
boundary cases and invalid inputs. Observed: starter rejected; repair passed. Decision: the local
metric is corrected; whether the model improved is not assessed. Assistance: the assistant made
and ran the predictions, the repair and this report, so the learner's own attempt is not assessed.
Next test: run the actual selector on fresh labelled alternatives.
Recorded: Challenge 19, Chen et al. (2021), pass@k sampling semantics. Next track: building APIs.
