# Challenge 13: Paired-case check for evidence-insensitive models

## First attempt (written before the fix)

**What a perfect paired score establishes:** On these four frozen fixtures, the model's
output matched the label for both members of each pair. That is all. It does not show
that the model read the *user's limit*, because the limit is 45 minutes in every case.
It also says nothing about overall recommendation quality, calendar feasibility or live
behaviour.

**Two explanations for a suspiciously high score:**
1. *The evaluator is lenient.* The scorer credits a pair when only one member is correct,
   so an always-`fits` model scores 2/2.
2. *The model takes a shortcut that the fixtures don't vary.* For example, it compares
   the duration with a hard-coded threshold of about 50 minutes and never reads the limit.

**Distinguishing experiment:** Score the always-`fits` mock. If it gets 2/2, explanation
1 holds. Then score a limit-blind mock that is correct on every fixture. A 2/2 result
for it means a sound evaluator still can't detect explanation 2. Prediction: the starter
scores always-`fits` as 2/2, and after the fix both the limit-blind and limit-aware
mocks score 2/2.

## Result

| Starter (`any`) | expected | got |
|---|---|---|
| always-fits | (0, 2) | (2, 2) ✗ |
| long=None | (1, 2) | (2, 2) ✗ |
| long={} | (1, 2) | (2, 2) ✗ |
| other 4 output cases, order-invariance check, 2 invalid inputs | n/a | all passed |

Fix: `passed += any(correct)` → `passed += all(correct)`. After the fix, `python3 check.py`
reports that all public checks pass.

`python3 probe_limit_blind.py`: the limit-blind and limit-aware mocks both score (2, 2)
on the frozen benchmark. **This confirms explanation 2.** On a proposed pair that keeps
the duration and changes the limit (30 of 45 minutes → `fits`; 30 of 20 minutes →
`exceeds`; labels predicted before running), only the limit-aware mock passes.

## Reflection

"The answer changed when the evidence changed" is necessary but not sufficient. The
answer can change for the right outcome but the wrong reason (a fixed threshold instead
of the stated limit). It can also change in the wrong direction (the reversed fixture).
Only evidence the benchmark actually varies is tested. The model's reasoning stays
unobserved either way: matching labels show what it output, not why.

## Handoff (3 sentences)

The starter scorer used `any()`, so a model that answers `fits` for every case got full
paired credit (2/2 instead of 0/2), and missing or malformed answers were hidden the same
way; I confirmed this by running all 7 output cases, the order check and both
invalid-input checks, and 3 output cases failed. Changing `any` to `all` makes every
public check pass, and I accept that one-line local correction to the evaluator, which
leaves the frozen fixtures and checks unchanged. Still open: a model that ignores the
user's limit also scores 2/2 because the limit never varies; real model behaviour hasn't
been tested; and the limit-varying pair is only proposed, not added to the benchmark.
