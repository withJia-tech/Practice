# Evaluation claim

**Claim:** session-disjoint; users may overlap.

Every result from this repository is reported with this claim beside it. If the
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
| Split unit approved by | _Pending: a person signs here before this claim is used_ |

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
