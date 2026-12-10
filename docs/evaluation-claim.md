# Evaluation claim

**Phase 1 claim:** session-disjoint; users may overlap. Phase 3 has its own
claim, further down.

Every result from this repository is reported with its claim beside it. If the
split unit or the frozen test membership changes, that is a new evaluation:
write a new claim and say what changed.

## Split

| Item | Value |
|---|---|
| Data | Synthetic shopping cases: `leakage_demo.make_cases(seed=0)`, 209 cases from 60 sessions |
| Split unit | Session (`session_id`) |
| Frozen test sessions | `data/test_sessions.txt`: 12 sessions |
| How the membership was produced | `leakage_demo.split_cases(make_cases(seed=0), seed=0)` |
| Partition sizes | 166 development cases, 43 test cases |
| Contract | C1 no session on both sides, C2 every case exactly once, C3 deterministic: passing |
| Split unit approved by | _Pending: project owner_ |

## Result

| Model | Test accuracy | Chance |
|---|---|---|
| 1-nearest-neighbour on query tokens | 0.42 | 0.25 (4 intents) |

For comparison, the leaky row-level split scored 0.67 on the same data (seed 0).

## What this claim does not cover

- **Users overlap.** 11 users have sessions on both sides. The result does not
  show generalisation to unseen customers. Grouping by `user_id` would.
- **Session IDs are trusted.** Related cases with different session IDs would
  not be caught.
- **Only leakage between related cases (L3.2) is checked.** Preprocessing fitted
  on all data (L1), features not available at prediction time (L2), time order
  (L3.1) and test sampling bias (L3.3) are not.
- **Small sample.** 43 test cases come from 12 sessions. Cases within a session
  are correlated, so a confidence interval should resample sessions, not cases.
- **Synthetic data.** The size of the leakage gap reflects how the data was
  built. It illustrates the mechanism and is not a real-world estimate.

---

# Phase 3 claim

**Claim:** Given the first *k* turns of an unseen session, predicts later
intents; sessions disjoint, users may overlap. (D3, approved by the project
owner on 10 Dec 2026.)

## Split

| Item | Value |
|---|---|
| Data | Synthetic: `phase3.make_turns(seed=0)`, 200 turns from 60 sessions; intent changes within 35 sessions |
| Test sessions | The same frozen 12 in `data/test_sessions.txt`, chosen before any phase 3 result |
| Revealed | First *k* turns of each test session, text only (no intent labels) |
| Predicted | Every later turn of each test session; its text is never shown to the predictor |
| Contract | No test session in training, nothing from turn *k* onward revealed, no labels revealed: passing at *k* = 1 and 2 |

## Result

95% intervals resample whole sessions (2,000 resamples).

| Predictor | *k* = 1 (23 turns, 12 sessions) | *k* = 2 (11 turns, 7 sessions) |
|---|---|---|
| Most common intent (baseline) | 0.22 (0.00–0.44) | 0.36 (0.00–0.75) |
| Last revealed turn (baseline) | 0.43 (0.19–0.69) | 0.27 (0.07–0.60) |
| All revealed turns (model) | 0.43 (0.19–0.69) | 0.09 (0.00–0.33) |
| *Forbidden: copy the true label of the last revealed turn* | *0.48* | *0.45* |

Chance with 4 intents is 0.25. The forbidden row is not a predictor; it shows
the score if revealed labels had leaked.

**Reading the result:** the model does not beat the last-revealed baseline at
*k* = 1 and does worse at *k* = 2, likely because older revealed text outvotes
the latest turn after an intent change. Every interval is wide and overlaps
chance. **This test set is too small to show that any predictor works.**

## What this claim does not cover

- **Too few test turns.** 23 and 11 turns from 12 and 7 sessions. A larger
  frozen test set would be a new evaluation and needs the project owner's
  approval.
- **Users overlap**, as in phase 1.
- **Generator assumptions decide the result.** Intent changes with
  probability 0.3 per turn, a change is always stated outright, and other turns
  are explicit with probability 0.3. These are synthetic choices, not measured
  shopper behaviour.
- **Synthetic data shows that the test setup is rigorous, not that intent
  prediction works.**
