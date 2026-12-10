# Challenge 16: Does repetition make a recommendation more factual?

Paper: Min et al., *FActScore* (2023), Fig. 1 and §3.1. This is a simplified adaptation
with an explicit distinct-claim policy. It is **not** a reproduction of FActScore.

## First attempt (written before editing)

**Claim.** `score()` should measure: *of the distinct canonical claims in the output,
what share does the fixture author label as supported?* It does **not** measure
whether the recommendation is useful, complete or appropriate. It also does not show
that extraction or the alias map is correct.

**Two competing explanations for an unexpectedly high score (0.9)**

| | Explanation | What it implies |
|---|---|---|
| A | The recommendation really is mostly supported content | The score tracks *what is said* |
| B | The evaluator counts *occurrences*, so repeating a supported claim inflates it | The score tracks *how often it is said* |

**Distinguishing experiment.** Keep the distinct claims fixed at `{priority_fit, scheduled}`
and change only how often each one appears.

| Input | Prediction if A | Prediction if B | Observed (starter) |
|---|---|---|---|
| 1× priority_fit, 1× scheduled | 0.5 | 0.5 | 0.5 |
| 9× priority_fit, 1× scheduled | 0.5 | **0.9** | **(9, 10, 0.9)** |
| 1× priority_fit, 4× scheduled | 0.5 | **0.2** | **(1, 5, 0.2)** |

The content never changed, but the score moved in **both** directions. That rules out A.
The deflation row is the decisive one: if model behaviour had improved, it could not
make the score *drop*.

**How my own claim could be false**
- The alias map may be wrong in context. "Supports the goal" can be true while
  "matches the stated priority" is false. If so, merging them hides an unsupported claim.
- "Distinct claim" is only as fine-grained as the extractor makes it. If the extractor
  splits or merges claims differently, the denominator changes with no change in facts.
- Deduplication is a **policy choice**, not a fact about truth. A rubric could defensibly
  weight emphasis, and under that rubric repetition would *not* be a bug.

## Failure record

**What failed → evidence → implication → decision → uncertainty**

- **What failed:** the unit of measurement. `units` was a list (occurrences), not a set
  (canonical claims).
- **Evidence:** the starter returned `(9, 10, 0.9)` for 9× priority_fit + scheduled, where
  the spec requires `(1, 2, 0.5)`. It also returned `(2, 3, 0.667)` for an alias plus its
  canonical ID, and `(0, 2, 0.0)` for `invented ×2`. `check_evaluate.py` failed on case 2.
- **Implication:** any score the starter produced is untrustworthy whenever an output
  repeated a claim or used an alias. A model could raise its score by repeating itself.
- **Repair (one line):** `units = [ALIASES.get(c, c) for c in claims]` → `units = {ALIASES.get(c, c) for c in claims}`
- **After:** all 14 public cases pass, including the reversal and input-preservation checks.
  The same three counterexamples now each return `(1, 2, 0.5)`.
- **Decision:** the local evaluator correction is **accepted**. Any score the starter
  produced earlier is **on hold**: rerun it before comparing. Production release is
  **not assessed**.
- **This is an evaluator correction, not improved model behaviour.** Before and after
  were scored on the same inputs. Only the ruler changed.
- **Remaining uncertainty:** claim extraction quality, whether the alias equivalences are
  correct, how good the evidence labels are, and whether a supported claim is also a
  *useful* one.

| Input | Before (starter) | After (repaired) |
|---|---|---|
| 9× priority_fit + scheduled | (9, 10, 0.9) | (1, 2, 0.5) |
| 4× scheduled + priority_fit | (1, 5, 0.2) | (1, 2, 0.5) |
| supports_goal, priority_fit, scheduled | (2, 3, 0.667) | (1, 2, 0.5) |
| invented ×2 | (0, 2, 0.0) | (0, 1, 0.0) |

## Stretch: second alias for an unsupported claim

`check_evaluate_stretch.py` adds `booked → scheduled` as a **test-only rubric v2**.
`evaluate.py`'s frozen rubric is not edited, because a new equivalence is a versioned
rubric change. Under v2, `["scheduled", "booked", "priority_fit"]` must score `(1, 2, 0.5)`.
The starter scores `(1, 3, 0.333)` and fails. A contrast assertion shows that the *frozen*
rubric treats `booked` as a separate, unknown, unsupported claim. That makes the rubric
dependency explicit rather than hidden.

## Reflection

*A response with a single supported claim scores 100%. What else would show it helps the
user decide?*

- **Always report the denominator.** `(1, 1, 1.0)` and `(40, 40, 1.0)` are not the same
  result. Set a minimum claim count before precision is interpreted at all.
- **Coverage/recall** against a fixture-authored list of *decision-relevant* claims:
  trade-offs, time cost, conflicts. FActScore measures precision only, so it cannot see
  what was left out.
- **Action claims need tool evidence.** "Scheduled" is false until a calendar write
  confirms it, whatever the precision score says.
- **Outcome evidence:** accept/override/decline rates *with reasons*, compared with a
  baseline recommendation. Even this shows preference, not that the scheduling worked.

**Principle:** define the unit of evidence before you calculate the metric.

## Evidence record

- **Claim:** repetition cannot change distinct-claim precision.
- **Check:** 14 public cases (with reversal and input-preservation checks), plus 4 stretch
  cases and 1 frozen-rubric contrast.
- **Observed:** the starter failed the public check and the stretch check. The repaired
  version passed both on **Python 3.13** in this environment. The brief's reference run
  was on 3.12.14.
- **Decision:** local evaluator correction verified. Production release not assessed.
- **Assistance:** the assistant wrote the first attempt, the repair, the stretch test and
  this record, and ran them all. This is not an independent learner attempt.
- **Next useful test:** a fresh recommendation with independently labelled claims and an
  independently authored alias map.

## Real-life translation: Getai shopping assistant (illustrative fixture)

The user asks: *"Rain jacket under $120, size M, I fly to Japan on 20 Dec."*
The claims extracted from Getai's reply map onto the challenge's IDs:

| Shopping claim | Challenge twin | Supported? | Evidence source |
|---|---|---|---|
| `under_budget` ($98 ≤ $120) | priority_fit | Yes | catalogue price |
| `fits_budget` (same claim, reworded) | supports_goal | alias → under_budget | — |
| `waterproof` / `size_m_available` | low_energy | Yes | spec sheet / stock feed |
| `reserved_for_you` | scheduled | **No** | no cart or order receipt |
| `arrives_before_trip` | any other ID | No | no shipping estimate |

| Reply | Starter (occurrences) | Fixed (distinct) |
|---|---|---|
| A: plain (budget + "reserved") | (1, 2, 0.5) | (1, 2, 0.5) |
| B: repeats the price point 4× + "reserved" | (4, 5, **0.8**) | (1, 2, 0.5) |
| C: repeats "reserved" 3× | (1, 4, **0.25**) | (1, 2, 0.5) |
| D: thin, budget only | (1, 1, 1.0) | (1, 1, 1.0) |
| E: fuller, one gap (no ETA) | (3, 4, 0.75) | (3, 4, 0.75) |

B and C say the same things, but the starter scored them 0.8 and 0.25. D outscores E
even though E is more helpful. In all of them, "reserved" stays false whatever the score.
