# Challenge 8 handoff: can the API justify every minute of `"feasible"`?

> **Disagreement with the brief, read first.** The brief's decision was to
> *"accept the bounded local correction"* (the per-minute `covers`). It is correct
> **inside** the contract: it had 0 disagreements with an exact oracle on 20,000
> integer-endpoint cases. Its correctness, though, depends on evidence endpoints being
> integers, and the API never checks that. Given `clear=[(10, 19.5)]`, the reference
> says **`"feasible"`** even though `[19.5, 20)` has no evidence. The starter said
> `"unknown"` there, so the fix **introduces a false `"feasible"` the starter did not
> have**. That happened in 171 of 20,000 half-minute cases, and every one was a false
> `"feasible"`.
> **Structural reason:** the promise is about intervals ("every instant of
> `[start, end)` is evidenced"). Sampling integer minutes checks a discretised
> copy of that promise. **Shipped instead:** an interval sweep that is exact for any
> endpoint type, with `availability()` unchanged and the public behaviour identical.

## Result

| | Starter | Brief's reference | **Shipped (sweep)** |
|---|---|---|---|
| Public labels | 6/7 | 7/7 | **7/7** |
| vs. oracle, integer endpoints (20k) | 1,848 wrong | 0 | **0** |
| vs. oracle, half-minute endpoints (20k) | 3,814 wrong | 171 wrong | **0** |
| Direction of every error | false `feasible` | false `feasible` | none |
| Split + duplicate + shuffle invariance (20k) | not checked | not checked | **20,000/20,000** |

Reproduce from this folder, in about 0.5 s, stdlib only:
`python3 check.py && python3 probe_boundary.py && python3 adversarial_check.py`

## 1. What `"feasible"` promises

For every instant `t` in `[start, end)`, some confirmed clear interval contains `t`,
**and** no confirmed busy interval overlaps the proposal (touching is allowed).
It promises nothing about consent, freshness or provider coverage.

## 2. Two explanations for a false `"feasible"`, and the input that separates them

| | Hypothesis | Where the gap is lost |
|---|---|---|
| **H1** | The API discards a gap that the adapter delivered. | `covers` |
| **H2** | The adapter overclaims, and the API computes correctly from false evidence. | Before the API |

**Distinguishing input:** call the API directly so no adapter is involved:
`availability(10, 20, [(10, 14), (15, 20)], [])`. The gap is in the API's own input.

- **Predicted (committed `87a3e1d` before any run):** starter → `"feasible"`, so **H1**.
- **Observed:** `"feasible"`. Prediction held.

**Trace:** the proposal is valid and `busy` is empty, so there is no conflict.
`covers` computes `min(10, 15) = 10 ≤ 10` and `max(14, 20) = 20 ≥ 20` and returns
`True`. Neither comparison reads the `14 → 15` boundary.
**Witness:** minute 14 is in neither `[10, 14)` nor `[15, 20)`.

## 3. The fix (only `covers` changed)

```python
cursor = start
for a, b in sorted(clear, key=lambda interval: interval[0]):
    if not a <= cursor:  return False        # real gap: nothing later starts earlier
    if b > cursor:
        cursor = b
        if cursor >= end: return True
return False
```

The cursor only moves through an interval that starts on ground already
evidenced, so `[start, cursor)` is always fully evidenced. Sort order affects only
whether the sweep finds coverage that exists; it can never lead the sweep to claim
coverage that doesn't exist. Comparisons are written so that NaN reads as "not covered".

The oracle in `adversarial_check.py` uses a different algorithm: it cuts the
proposal at every endpoint and tests each piece's midpoint. It is checked against
the public labels, and on integer evidence it agrees with the reference.

## 4. The same false `"feasible"` from the adapter side (H2)

This was the brief's "next test". I recorded the prediction in `bda2414` before
writing the test. Synthetic busy events `(30,40) (60,70) | (100,110) (130,140)`
come 2 per page, and **page 2 fails**.

| Proposal | Truth | Naive adapter (clear = complement of what it read) | Careful adapter (clear only up to last start read) |
|---|---|---|---|
| `[100, 110)` | conflict | **`feasible`, false** | `unknown` |
| `[115, 125)` | feasible | `feasible` (right by luck) | `unknown` |
| `[45, 55)` | feasible | `feasible` | `feasible` |
| `[65, 75)` | conflict | `conflict` | `conflict` |

All predictions held. **The starter, reference and shipped APIs all said
`"feasible"` for `[100, 110)`,** because no change to `covers` can detect evidence
that is well-formed but false. This is the brief's residual uncertainty ("assumes
the adapter labels coverage truthfully"), now with a concrete witness.

## 5. Open contract question (not changed, needs your decision)

The contract validates the *proposal* but says nothing about *evidence*. With clear
`[(10, 20)]` and malformed busy evidence:

| Busy input | Shipped answer |
|---|---|
| `(25, 15)` reversed | `feasible`: silently ignored |
| `(15, 12)` reversed | `conflict` |
| `(nan, 30)` | `feasible`: silently ignored |

Malformed busy evidence is inconsistently either dropped or treated as a conflict.
Dropping it fails in the dangerous direction. **Options:**
- **(a)** Validate evidence with the same rule as the proposal and raise `ValueError`.
- **(b)** Downgrade to `"unknown"` whenever any busy record can't be interpreted.

I'd pick **(a)**, because it fails loudly at the boundary. It extends the contract,
so I left it for you. Note that a unit error, such as busy `(900, 1200)` in
seconds, is well-formed, so no API-side check catches it. That one is pure H2.

## 6. Paper Club (Figure 1, Rajpurkar, Jia & Liang 2018)

| Question | Plausible answer shown | Fact needed before answering |
|---|---|---|
| "Which laws faced significant opposition?" | "later laws" | A sentence saying some law **faced significant opposition**. The passage says the later laws met *little* opposition, so the plausible span answers the opposite claim. |
| "What was the name of the 1937 treaty?" | "Bald Eagle Protection Act" | The treaty's **name**. The passage mentions "a 1937 treaty prohibiting the hunting of right and gray whales" but never names it. The nearby name belongs to a different law. |

The paper's design rule was that unanswerable questions are relevant to the
paragraph and the paragraph holds a plausible answer of the right type. The
probe `[(10,14), (15,20)]` follows the same rule: the evidence is relevant, and
the endpoints 10 and 20 make `"feasible"` look supported. The second question is
the starter's bug in miniature: a type-correct answer sits nearby while the
interior fact is absent. (DocQA + ELMo scored 85.8 → 66.3 F1; the paper reports
human performance on SQuAD 2.0 as 89.5 F1.)

## 7. Reflection

> *If a dashboard counted every well-formed response as a success, which failure would disappear?*

**The false `"feasible"`.** Every wrong answer in this drill was well-formed:
1,848 + 3,814 from the starter, 171 from the reference, and the naive adapter's
`[100, 110)`. Every one of them was a false `"feasible"`, which is the answer that
gives a performer a green light. Failed retrievals would vanish too, because they
come back as a well-formed `"unknown"`. A dashboard that sees these failures
needs labelled cases scored against an oracle, plus a field signal such as "a
`feasible` the performer later found was busy".

## 8. Evidence record

- **Decision:** ship the sweep `covers`. The public contract is unchanged.
- **Residual uncertainty:**
  - Adapter truthfulness (§4).
  - The evidence-validation gap (§5).
  - The careful adapter's horizon rule assumes the provider sorts by start time. I haven't tested that assumption.
- **Assistance:** this run was done by Claude, with the brief's starter, oracle and
  reference as inputs. **Your own attempt and independent transfer are still
  unassessed.** This record shouldn't count as either.
- **A fresh transfer test for you:** the provider sorts page results by
  *last-modified* instead of start time. Predict what the careful adapter returns
  for a busy event whose start falls before the horizon but which arrives on the
  failed page. Record the prediction before you build the case.
- **Adoption:** synthetic calls count 0 toward the more than 200 distinct people the
  milestone requires.
