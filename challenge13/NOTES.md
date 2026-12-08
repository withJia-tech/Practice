# Challenge 13: Paired-case check for evidence-insensitive models

> **Main finding.** The corrected evaluator still gives **(2, 2)** to a model that never reads the user's limit (`limit-blind` in `probe_mocks.py`). In all four frozen fixtures the limit is 45. So these pairs only test whether a model reads the *duration*. A perfect score does not show that it reads the *limit*.

## First attempt (written before running)

**What a perfect paired score shows.** On these four synthetic cases, the model's answer changed in the right direction each time the duration changed. That covers 30→60 minutes against a 45-minute limit, and a known→missing duration. It does **not** show that the model reads the limit, that it generalises to other durations, or that it reasons correctly.

**Two explanations for a suspiciously high score:**
1. **The evaluator is lenient.** It gives a pair credit when only one member is right, so a constant answer scores well.
2. **The fixtures are too narrow.** The model uses a shortcut that matches the fixtures but not the task, for example a fixed threshold near 45 minutes, or a lookup keyed on the duration string.

**Experiment that separates them.** Score an always-`fits` mock. If it gets full credit, explanation 1 holds (the evaluator is broken). Then score a mock that reads the duration but never the limit. If the fixed evaluator gives it full credit, explanation 2 holds (the fixtures are too narrow).

**A model that looks successful while ignoring the evidence.** The always-`fits` mock gets (2, 2) from the starter evaluator.

## Trace
The starter used `any(correct)`. Three output cases failed: always-fits, `long=None` and `long={}`. Each got (2, 2) instead of the expected score, because one correct member was enough to pass its pair. The fix is one token: `any` → `all`.

## Mock results under the corrected evaluator
| Mock | Frozen pairs | Pair with limit changed (30/45 vs 30/20) |
|---|---|---|
| always-fits | 0/2 | FAIL |
| always-unknown | 0/2 | FAIL |
| contrarian (answer changes, wrong direction) | 0/2 | FAIL |
| **limit-blind** | **2/2** | FAIL |
| correct | 2/2 | PASS |

I predicted the labels for the limit-changed pair (`fits`, `exceeds`) before running it.

## Reflection
"The answer changed when the evidence changed" is not enough. Answers can change for the wrong reason (contrarian mock) or in a way that happens to fit the fixtures (limit-blind mock). The answer can also follow a surface feature that moves along with the evidence. A pair only tests the dimension it varies. Each part of the evidence the model is supposed to use needs its own pair.

## Handoff (three sentences)
The starter evaluator used `any()`, so a single correct member passed its pair. An always-`fits` model got (2, 2), and the starter failed 3 of the 7 output checks. Changing `any` to `all` passes all 7 output checks, the order-invariance check and both invalid-input checks under Python 3.13, so I accept it as a local, bounded evaluator correction. Still uncertain: the frozen fixtures never change the limit, so a limit-blind model still scores (2, 2). Real model behaviour, other limits and durations, and anything beyond duration-evidence handling remain unverified until a pair that changes the limit is added to the benchmark.
